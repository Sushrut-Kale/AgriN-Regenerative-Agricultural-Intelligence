"""Generate a Grad-CAM overlay from the corresponding trained PyTorch checkpoint."""

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps
import torch
from torch import nn
from torchvision import models, transforms


def build_model(config):
    if config["task"] == "crop":
        model = models.mobilenet_v3_large(weights=None)
    else:
        model = models.efficientnet_b0(weights=None)
    model.classifier[-1] = nn.Linear(model.classifier[-1].in_features, len(config["labels"]))
    return model


def overlay(model, config, image):
    size = config["input_size"]
    transform = transforms.Compose([
        transforms.Resize((size, size)), transforms.ToTensor(), transforms.Normalize(config["mean"], config["std"]),
    ])
    activation = None

    def record(_module, _inputs, value):
        nonlocal activation
        activation = value
        value.retain_grad()

    hook = model.features[-1].register_forward_hook(record)
    try:
        logits = model(transform(image)[None])[0]
        probabilities = (logits.detach() / config["temperature"]).softmax(0)
        index = int(probabilities.argmax())
        if float(probabilities[index]) < config["threshold"] or config["labels"][index]["crop"] == "unknown":
            raise ValueError("The model abstained. No heatmap was generated.")
        logits[index].backward()
        weights = activation.grad.mean(dim=(2, 3), keepdim=True)
        heat = (weights * activation).sum(dim=1).clamp(min=0)[0].detach()
        if heat.max() <= heat.min():
            raise ValueError("The model produced no spatial contrast for this image.")
        heat = (heat - heat.min()) / (heat.max() - heat.min())
        matte = Image.fromarray(np.uint8(255 * heat.numpy())).resize(image.size, Image.Resampling.BILINEAR)
        matte = matte.point(lambda intensity: int(intensity * 0.60))
        return Image.composite(Image.new("RGB", image.size, "#ef542e"), image, matte), config["labels"][index]
    finally:
        hook.remove()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path, required=True, help="Crop or disease model directory")
    parser.add_argument("--image", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    config = json.loads((args.bundle / "manifest.json").read_text())
    model = build_model(config)
    model.load_state_dict(torch.load(args.bundle / "checkpoint.pt", map_location="cpu", weights_only=True))
    model.eval()
    with Image.open(args.image) as source:
        image = ImageOps.exif_transpose(source).convert("RGB")
    explained, classification = overlay(model, config, image)
    explained.save(args.output)
    print(json.dumps(classification))


if __name__ == "__main__":
    main()
