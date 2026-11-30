"""Transfer learning, calibration, evaluation and ONNX export for AgriScan."""

import argparse
from collections import Counter
from copy import deepcopy
from hashlib import file_digest
from io import BytesIO
import json
from pathlib import Path
from time import perf_counter
import random
from zipfile import ZipFile

import numpy as np
import onnxruntime as ort
from PIL import Image, ImageOps
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
import torch
from torch import nn
from torch.utils.data import Dataset, DataLoader
from torchvision import models, transforms

from ml.vision.datasets import DATASET, REVISION, prepare

SIZE = 224
MEAN = (0.485, 0.456, 0.406)
STD = (0.229, 0.224, 0.225)


class Leaves(Dataset):
    def __init__(self, archive, rows, task, labels, training=False):
        self.archive = ZipFile(archive)
        self.rows = rows
        self.targets = [labels.index(row.label(task)) for row in rows]
        augment = [transforms.RandomHorizontalFlip(), transforms.RandomRotation(12), transforms.ColorJitter(0.15, 0.15)] if training else []
        self.transform = transforms.Compose([
            *augment, transforms.Resize((SIZE, SIZE), antialias=True), transforms.ToTensor(), transforms.Normalize(MEAN, STD),
        ])

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, index):
        with Image.open(BytesIO(self.archive.read(self.rows[index].name))) as source:
            image = ImageOps.exif_transpose(source).convert("RGB")
        return self.transform(image), self.targets[index]


def model_for(task, count, frozen):
    if task == "crop":
        model = models.mobilenet_v3_large(weights=models.MobileNet_V3_Large_Weights.DEFAULT)
    else:
        model = models.efficientnet_b0(weights=models.EfficientNet_B0_Weights.DEFAULT)
    if frozen:
        model.requires_grad_(False)
    model.classifier[-1] = nn.Linear(model.classifier[-1].in_features, count)
    return model


@torch.no_grad()
def evaluate(model, loader, device):
    model.eval()
    logits, targets = [], []
    for images, labels in loader:
        logits.append(model(images.to(device)).cpu())
        targets.append(labels)
    return torch.cat(logits), torch.cat(targets)


def calibrate(logits, targets):
    # Fit a scalar only on validation logits. Optimize in log space to keep it positive.
    log_temperature = torch.zeros(1, requires_grad=True)
    optimizer = torch.optim.LBFGS([log_temperature], max_iter=40, line_search_fn="strong_wolfe")
    def closure():
        optimizer.zero_grad()
        loss = nn.functional.cross_entropy(logits / log_temperature.exp().clamp(0.05, 20), targets)
        loss.backward()
        return loss
    optimizer.step(closure)
    return float(log_temperature.detach().exp().clamp(0.05, 20).item())


def metrics(logits, targets, temperature, threshold, names):
    probs = (logits / temperature).softmax(1)
    confidence, predicted = probs.max(1)
    correct = predicted.eq(targets).float()
    kept = confidence >= threshold
    ece = 0.0
    for chunk in torch.tensor_split(confidence.argsort(), 15):
        if chunk.numel():
            ece += len(chunk) / len(targets) * abs(correct[chunk].mean().item() - confidence[chunk].mean().item())
    return {
        "samples": len(targets),
        "accuracy": accuracy_score(targets, predicted),
        "top_3_accuracy": probs.topk(min(3, probs.shape[1]), dim=1).indices.eq(targets[:, None]).any(1).float().mean().item(),
        "expected_calibration_error": ece,
        "accepted_fraction": kept.float().mean().item(),
        "accepted_accuracy": correct[kept].mean().item() if kept.any() else None,
        "classification": classification_report(
            targets, predicted, labels=list(range(len(names))), target_names=names, output_dict=True, zero_division=0,
        ),
        "confusion_matrix": confusion_matrix(targets, predicted, labels=list(range(len(names)))).tolist(),
    }


def run(task, archive, splits, skipped, args, device):
    labels = sorted({json.dumps(row.label(task), sort_keys=True) for row in splits["train"]})
    labels = [json.loads(label) for label in labels]
    datasets = {name: Leaves(archive, rows, task, labels, name == "train") for name, rows in splits.items()}
    loaders = {
        name: DataLoader(dataset, batch_size=args.batch_size, shuffle=name == "train")
        for name, dataset in datasets.items()
    }
    model = model_for(task, len(labels), args.freeze_backbone).to(device)
    optimizer = torch.optim.AdamW(
        filter(lambda p: p.requires_grad, model.parameters()), lr=args.learning_rate, weight_decay=0.0001,
    )
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=args.epochs)
    counts = Counter(datasets["train"].targets)
    weights = torch.tensor([1 / np.sqrt(counts[i]) for i in range(len(labels))], dtype=torch.float32, device=device)
    loss_fn = nn.CrossEntropyLoss(weight=weights)
    destination = args.output / task
    destination.mkdir(parents=True, exist_ok=True)
    best_loss = float("inf")
    stale = 0
    best_state = None
    for epoch in range(args.epochs):
        model.train()
        if args.freeze_backbone:
            model.features.eval()
        for images, targets in loaders["train"]:
            optimizer.zero_grad()
            loss = loss_fn(model(images.to(device)), targets.to(device))
            loss.backward()
            optimizer.step()
        scheduler.step()
        val_logits, val_targets = evaluate(model, loaders["validation"], device)
        val_loss = nn.functional.cross_entropy(val_logits, val_targets).item()
        print(f"{task} epoch {epoch + 1}/{args.epochs} validation loss {val_loss:.4f}", flush=True)
        if val_loss < best_loss:
            best_loss = val_loss
            stale = 0
            best_state = deepcopy(model.state_dict())
            torch.save(best_state, destination / "checkpoint.pt")
        else:
            stale += 1
        if stale >= args.patience:
            break
    model.load_state_dict(best_state)
    val_logits, val_targets = evaluate(model, loaders["validation"], device)
    temperature = calibrate(val_logits, val_targets)
    test_logits, test_targets = evaluate(model, loaders["test"], device)
    names = [f"{item['crop']} / {item['condition']}" if task == "disease" else item["crop"] for item in labels]
    artifact = destination / "model.onnx"
    model.cpu().eval()
    sample = datasets["test"][0][0][None]
    torch.onnx.export(model, sample, str(artifact), input_names=["image"], output_names=["logits"], opset_version=17, dynamo=False)
    session = ort.InferenceSession(str(artifact), providers=["CPUExecutionProvider"])
    actual = session.run(None, {"image": sample.numpy()})[0]
    with torch.no_grad():
        np.testing.assert_allclose(actual, model(sample).numpy(), rtol=1e-3, atol=2e-4)
    times = []
    for _ in range(20):
        start = perf_counter()
        session.run(None, {"image": sample.numpy()})
        times.append((perf_counter() - start) * 1000)
    with artifact.open("rb") as stream:
        checksum = file_digest(stream, "sha256").hexdigest()
    manifest = {
        "task": task, "version": args.version + "-" + task, "input_size": SIZE,
        "mean": MEAN, "std": STD, "labels": labels, "temperature": temperature,
        "threshold": args.threshold, "sha256": checksum,
        "dataset": {"id": DATASET, "revision": REVISION, "license": "CC-BY-SA-3.0"},
        "training": {"epochs": epoch + 1, "seed": args.seed, "device": str(device), "max_per_condition": args.limit, "frozen_backbone": args.freeze_backbone},
    }
    report = {
        "dataset": manifest["dataset"],
        "split_sizes": {name: len(dataset) for name, dataset in datasets.items()},
        "class_distribution": {name: dict(Counter(names[i] for i in dataset.targets)) for name, dataset in datasets.items()},
        "removed_or_group_excluded": skipped,
        "plantvillage_official_test": metrics(test_logits, test_targets, temperature, args.threshold, names),
        "cpu_median_model_runtime_ms": float(np.median(times)),
        "artifact_bytes": artifact.stat().st_size,
        "external_field_evaluation": None,
        "unknown_image_evaluation": None,
        "mobile_latency_ms": None,
    }
    (destination / "metrics.json").write_text(json.dumps(report, indent=2) + "\n")
    (destination / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"{task} exported to {destination}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("ml/vision/data/plantvillage"))
    parser.add_argument("--output", type=Path, default=Path("ml/vision/artifacts"))
    parser.add_argument("--task", choices=("both", "crop", "disease"), default="both")
    parser.add_argument("--version", required=True)
    parser.add_argument("--crops", nargs="*", default=[])
    parser.add_argument("--epochs", type=int, default=25)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--learning-rate", type=float, default=0.0001)
    parser.add_argument("--threshold", type=float, default=0.7)
    parser.add_argument("--patience", type=int, default=5)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--limit", type=int, default=0, help="Optional pilot cap per crop-condition class")
    parser.add_argument("--freeze-backbone", action="store_true")
    args = parser.parse_args()
    if min(args.epochs, args.batch_size, args.patience) < 1 or not 0 < args.threshold <= 1:
        parser.error("epochs, batch size and patience must be positive and threshold must be between zero and one")
    random.seed(args.seed)
    np.random.seed(args.seed)
    torch.manual_seed(args.seed)
    torch.set_num_threads(4)
    device = torch.device("cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu")
    archive, splits, skipped = prepare(args.data, set(args.crops), args.limit, args.seed)
    print(f"Training on {device} with {[(name, len(rows)) for name, rows in splits.items()]}", flush=True)
    for task in (("crop", "disease") if args.task == "both" else (args.task,)):
        run(task, archive, splits, skipped, args, device)


if __name__ == "__main__":
    main()
