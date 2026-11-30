"""Runtime contract shared by the exported AgriScan crop and disease classifiers."""

from dataclasses import dataclass
from functools import lru_cache
from hashlib import file_digest
from io import BytesIO
import json
import os
from pathlib import Path
from threading import Lock

import numpy as np
from PIL import Image, ImageOps


class InvalidImage(ValueError):
    pass


class ModelUnavailable(RuntimeError):
    pass


def decode_image(data: bytes) -> Image.Image:
    try:
        with Image.open(BytesIO(data), formats=("JPEG", "PNG", "WEBP")) as image:
            if image.width * image.height > 24_000_000 or getattr(image, "is_animated", False):
                raise InvalidImage("Use a single image with at most 24 megapixels.")
            return ImageOps.exif_transpose(image).convert("RGB")
    except (OSError, Image.DecompressionBombError, SyntaxError, ValueError) as error:
        raise InvalidImage("The image could not be decoded or exceeds the supported limits.") from error


def image_quality(image: Image.Image) -> dict:
    sample = image.convert("L")
    sample.thumbnail((256, 256))
    pixels = np.asarray(sample, dtype=np.float32)
    exposure = float(np.mean(pixels))
    issues = []
    if min(image.size) < 160:
        issues.append("LOW_RESOLUTION")
    if exposure < 28 or exposure > 230:
        issues.append("POOR_EXPOSURE")
    if min(sample.size) > 2:
        center = pixels[1:-1, 1:-1]
        laplacian = pixels[1:-1, :-2] + pixels[1:-1, 2:] + pixels[:-2, 1:-1] + pixels[2:, 1:-1] - 4 * center
        if float(np.var(laplacian)) < 18:
            issues.append("POSSIBLE_BLUR")
    return {"width": image.width, "height": image.height, "issues": issues}


@dataclass
class Classifier:
    session: object
    manifest: dict
    path: Path

    def predict(self, image: Image.Image) -> list[dict]:
        config = self.manifest
        size = config["input_size"]
        resized = image.resize((size, size), Image.Resampling.BILINEAR)
        pixels = np.asarray(resized, dtype=np.float32) / 255
        mean = np.asarray(config["mean"], dtype=np.float32)
        std = np.asarray(config["std"], dtype=np.float32)
        batch = ((pixels - mean) / std).transpose(2, 0, 1)[None]
        values = self.session.run(None, {self.session.get_inputs()[0].name: batch})[0]
        if values.shape != (1, len(config["labels"])) or not np.isfinite(values).all():
            raise ModelUnavailable("Model returned invalid logits")
        scores = values[0].astype(np.float64) / config["temperature"]
        probabilities = np.exp(scores - scores.max())
        probabilities /= probabilities.sum()
        indices = np.argsort(-probabilities)
        return [
            {**config["labels"][i], "confidence": float(probabilities[i])}
            for i in indices
        ]


_load_lock = Lock()


@lru_cache(maxsize=4)
def _load(root: Path, task: str) -> Classifier:
    bundle = root / task
    manifest_path = bundle / "manifest.json"
    artifact = bundle / "model.onnx"
    if not manifest_path.is_file() and not artifact.is_file():
        raise FileNotFoundError(task)
    try:
        import onnxruntime as ort

        config = json.loads(manifest_path.read_text())
        labels = config["labels"]
        size = int(config["input_size"])
        with artifact.open("rb") as stream:
            if file_digest(stream, "sha256").hexdigest() != config["sha256"]:
                raise ValueError("artifact checksum mismatch")
        if (
            config["task"] != task or not config["version"]
            or not 32 <= size <= 1024 or config["input_size"] != size
            or len(labels) < 2 or not all(
                label.get("crop") and (task != "disease" or label.get("condition"))
                for label in labels
            )
            or not 0 < float(config["temperature"]) <= 100
            or not 0 < float(config["threshold"]) <= 1
            or len(config["mean"]) != 3 or not np.isfinite(config["mean"]).all()
            or len(config["std"]) != 3 or not np.isfinite(config["std"]).all() or min(config["std"]) <= 0
        ):
            raise ValueError("invalid model metadata")
        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        options.inter_op_num_threads = 1
        session = ort.InferenceSession(str(artifact), sess_options=options, providers=["CPUExecutionProvider"])
        inputs, outputs = session.get_inputs(), session.get_outputs()
        if (
            len(inputs) != 1 or len(outputs) != 1
            or inputs[0].type != "tensor(float)" or outputs[0].type != "tensor(float)"
            or len(inputs[0].shape) != 4 or inputs[0].shape[1:] != [3, size, size]
            or len(outputs[0].shape) != 2 or outputs[0].shape[1] != len(labels)
            or any(isinstance(tensor.shape[0], int) and tensor.shape[0] != 1 for tensor in (inputs[0], outputs[0]))
        ):
            raise ValueError("model tensor contract mismatch")
        return Classifier(session, config, artifact)
    except Exception as error:
        raise ModelUnavailable(f"Could not initialize {task} model") from error


def get_classifier(task: str) -> Classifier:
    root = Path(os.getenv("VISION_MODEL_DIR") or Path(__file__).resolve().parents[3] / "ml/vision/artifacts")
    with _load_lock:
        return _load(root.resolve(), task)


def model_catalogue() -> list[dict]:
    models = []
    for task in ("crop", "disease"):
        try:
            config = get_classifier(task).manifest
        except FileNotFoundError:
            models.append({"task": task, "status": "MODEL_NOT_DEPLOYED"})
        except ModelUnavailable:
            models.append({"task": task, "status": "PROVIDER_UNAVAILABLE"})
        else:
            models.append({
                "task": task,
                "status": "READY",
                "version": config["version"],
                "crops": sorted({label["crop"] for label in config["labels"] if label["crop"] != "unknown"}),
            })
    return models
