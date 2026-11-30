"""Evaluate frozen AgriScan exports against the pinned PlantDoc official test split."""

import argparse
from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
from zipfile import ZipFile

from huggingface_hub import hf_hub_download
import imagehash
from PIL import Image
import pyarrow.parquet as parquet
from sklearn.metrics import accuracy_score, classification_report

from backend.app.services.vision_model import InvalidImage, decode_image, get_classifier, image_quality

DATASET = "geraldmc/plantdoc-full"
REVISION = "bd2f049c3900606ab5713ac08cc750d52a503eb9"
ALIASES = {
    ("maize", "gray leaf spot"): "cercospora leaf spot gray leaf spot",
    ("maize", "leaf blight"): "northern leaf blight",
    ("maize", "rust"): "common rust",
    ("tomato", "mold"): "leaf mold",
    ("tomato", "mosaic virus"): "tomato mosaic virus",
    ("tomato", "yellow virus"): "tomato yellow leaf curl virus",
    ("tomato", "two spotted spider mites"): "spider mites two-spotted spider mite",
}


def plantvillage_fingerprints(path):
    print("Indexing the PlantVillage color archive for cross-dataset leakage checks.", flush=True)
    exact, perceptual = set(), set()
    with ZipFile(path) as archive:
        for name in archive.namelist():
            if not name.startswith("raw/color/") or name.endswith("/"):
                continue
            data = archive.read(name)
            exact.add(sha256(data).digest())
            with Image.open(BytesIO(data)) as image:
                perceptual.add(str(imagehash.phash(image)))
    return exact, perceptual


def label_for(task, row):
    host = row["host"].casefold()
    crop = "maize" if host == "corn" else host
    condition = row["disease"].casefold()
    return (crop,) if task == "crop" else (crop, ALIASES.get((crop, condition), condition))


def field_rows(root):
    for index in range(2):
        fname = f"train-{index:05d}-of-00002.parquet"
        path = root / fname
        if not path.exists():
            path = hf_hub_download(DATASET, "data/" + fname, repo_type="dataset", revision=REVISION)
        for batch in parquet.ParquetFile(path).iter_batches(batch_size=16, columns=["image", "split", "host", "disease"]):
            for row in batch.to_pylist():
                if row["split"] == "test":
                    yield row


def summary(expected, predicted, decisions):
    if not expected:
        return {"samples": 0}
    accepted = [index for index, keep in enumerate(decisions) if keep]
    return {
        "samples": len(expected),
        "accuracy_before_rejection": accuracy_score(expected, predicted),
        "accepted_samples": len(accepted),
        "accepted_accuracy": accuracy_score([expected[i] for i in accepted], [predicted[i] for i in accepted]) if accepted else None,
        "classification": classification_report(expected, predicted, output_dict=True, zero_division=0),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifacts", type=Path, required=True)
    parser.add_argument("--plantvillage", type=Path, default=Path("ml/vision/data/plantvillage/data.zip"))
    parser.add_argument("--plantdoc", type=Path, default=Path("ml/vision/data/plantdoc"))
    args = parser.parse_args()
    os.environ["VISION_MODEL_DIR"] = str(args.artifacts)
    classifiers = {task: get_classifier(task) for task in ("crop", "disease")}
    known = {
        task: {
            tuple(label[key] for key in (("crop",) if task == "crop" else ("crop", "condition")))
            for label in model.manifest["labels"]
        }
        for task, model in classifiers.items()
    }
    stats = {task: ([], [], [], []) for task in classifiers}
    exact, perceptual = plantvillage_fingerprints(args.plantvillage)
    exclusions = Counter()
    for row in field_rows(args.plantdoc):
        payload = row["image"]["bytes"]
        try:
            image = decode_image(payload)
        except (InvalidImage, TypeError):
            exclusions["invalid_image"] += 1
            continue
        digest, fingerprint = sha256(payload).digest(), str(imagehash.phash(image))
        if digest in exact or fingerprint in perceptual:
            exclusions["matched_existing_hash"] += 1
            continue
        exact.add(digest)
        perceptual.add(fingerprint)
        adequate = not image_quality(image)["issues"]
        for task, model in classifiers.items():
            expected, predicted, decisions, unknown = stats[task]
            label = label_for(task, row)
            top = model.predict(image)[0]
            keep = adequate and top["confidence"] >= model.manifest["threshold"]
            if label not in known[task]:
                unknown.append(not keep)
            else:
                expected.append(" / ".join(label))
                predicted.append(" / ".join(top[key] for key in (("crop",) if task == "crop" else ("crop", "condition"))))
                decisions.append(keep)

    for task, (expected, predicted, decisions, unknown) in stats.items():
        file = args.artifacts / task / "metrics.json"
        metrics = json.loads(file.read_text())
        metrics["external_field_evaluation"] = {
            "dataset": DATASET, "revision": REVISION, "split": "test",
            "exclusions": dict(exclusions), **summary(expected, predicted, decisions),
        }
        metrics["unknown_image_evaluation"] = {
            "scope": "PlantDoc test images with crops or crop-condition pairs outside the pilot coverage",
            "samples": len(unknown), "rejected_fraction": sum(unknown) / len(unknown) if unknown else None,
        }
        file.write_text(json.dumps(metrics, indent=2) + "\n")
        print(task, len(expected), "in scope;", len(unknown), "out of scope", flush=True)


if __name__ == "__main__":
    main()
