"""
AgriN Crop Disease Diagnostics & Computer Vision Provider Architecture
========================================================================
Provider Hierarchy:
- DiseaseDiagnosticProvider (Abstract Base)
  ├── LocalVisionModelProvider (Local ONNX/TorchScript vision classifier)
  └── ExternalModelProvider    (Secure REST inference endpoint)

Safety & Diagnostic Guardrails (Requirements 8, 9, 10, 25):
- Strict Image Validation: magic byte verification, MIME limits, size bounds (1KB to 10MB), path traversal rejection.
- Clear AI Screening vs Confirmed Diagnosis distinction.
- Confidence Threshold Gating: Confidence < 0.70 yields `REVIEW_REQUIRED`.
- Non-fabrication: If model checkpoint is absent, returns `MODEL_NOT_DEPLOYED` without fake pathogen labels.
- Responsible Advisory: Never recommends unsafe chemical pesticide dosages; focuses on IPM cultural practices and KVK extension verification.
"""

from typing import Dict, Any, List, Optional
from datetime import datetime, timezone
import os
import logging
from io import BytesIO
import math
from urllib.parse import urlsplit

import httpx

from backend.app.services.crop_health_references import KVK_DIRECTORY, reference_for
from backend.app.services.vision_model import (
    InvalidImage, ModelUnavailable, decode_image, get_classifier, image_quality,
)

logger = logging.getLogger(__name__)

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
MAX_IMAGE_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB
MIN_IMAGE_SIZE_BYTES = 1024               # 1 KB

# Magic byte signatures
MAGIC_BYTES = {
    "JPEG": b"\xff\xd8\xff",
    "PNG": b"\x89PNG\r\n\x1a\n",
    "WEBP": b"RIFF"
}

# Standard Supported Crop Diagnostic Taxonomy
SUPPORTED_DIAGNOSTIC_CROPS = {
    "cotton", "rice", "wheat", "maize", "soybean", "sugarcane", 
    "potato", "tomato", "chilli", "groundnut", "pigeonpea", "sorghum"
}


class DiseaseDiagnosticProvider:
    """Abstract interface for plant foliage diagnostic providers."""
    @property
    def provider_id(self) -> str:
        raise NotImplementedError

    @property
    def provider_name(self) -> str:
        raise NotImplementedError

    def is_available(self) -> bool:
        raise NotImplementedError

    def predict(
        self,
        image_bytes: bytes,
        crop_hint: Optional[str] = None,
        symptoms_description: Optional[str] = None
    ) -> Dict[str, Any]:
        raise NotImplementedError


class LocalVisionModelProvider(DiseaseDiagnosticProvider):
    """
    Production Local Model Provider.
    Loads and executes a quantized local classifier (e.g. MobileNetV4 / EfficientNet / ViT).
    If no checkpoint exists at `model_path`, explicitly returns `MODEL_NOT_DEPLOYED`.
    """
    def __init__(self, task: str = "disease"):
        self.task = task

    @property
    def provider_id(self) -> str:
        return "local_vision_model"

    @property
    def provider_name(self) -> str:
        return "AgriScan ONNX classifier"

    def is_available(self) -> bool:
        try:
            get_classifier(self.task)
            return True
        except (FileNotFoundError, ModelUnavailable):
            return False

    def predict(self, image_bytes, crop_hint=None, symptoms_description=None):
        try:
            classifier = get_classifier(self.task)
        except FileNotFoundError:
            return unassessed("MODEL_NOT_DEPLOYED")
        except ModelUnavailable:
            logger.exception("AgriScan model initialization failed")
            return unassessed("PROVIDER_UNAVAILABLE")

        try:
            predictions = classifier.predict(decode_image(image_bytes))
        except InvalidImage:
            return unassessed("INVALID_IMAGE")
        except Exception:
            logger.exception("AgriScan inference failed")
            return unassessed("PROVIDER_UNAVAILABLE")

        best = predictions[0]
        deployment = {"model_version": classifier.manifest["version"], "model_deployed": True}
        if best["crop"] == "unknown":
            return {**unassessed("UNSUPPORTED_CROP"), **deployment}
        if best["confidence"] < classifier.manifest["threshold"]:
            return {**unassessed("REVIEW_REQUIRED"), **deployment}
        if crop_hint and crop_hint.strip().casefold() != best["crop"].casefold():
            return {**unassessed("REVIEW_REQUIRED"), **deployment, "reason_code": "CROP_HINT_MISMATCH"}
        return {
            "status": "ASSESSED",
            "diagnosis_status": "SCREENING_COMPLETED",
            "crop": best["crop"],
            "scientific_name": best.get("scientific_name"),
            "condition": best.get("condition"),
            "confidence": best["confidence"],
            "top_predictions": predictions[:3],
            "severity": None,
            "is_synthetic": False,
            **deployment,
        }


def unassessed(status):
    return {
        "status": status, "diagnosis_status": "NOT_ASSESSED",
        "confidence": 0.0, "model_deployed": False, "is_synthetic": False,
    }


class ExternalModelProvider(DiseaseDiagnosticProvider):
    """External secure REST inference provider for high-throughput cloud triage."""
    def __init__(self, endpoint_url: Optional[str] = None, api_key: Optional[str] = None):
        self.endpoint_url = endpoint_url or os.getenv("DISEASE_MODEL_ENDPOINT")
        self.api_key = api_key or os.getenv("DISEASE_MODEL_API_KEY")

    @property
    def provider_id(self) -> str:
        return "external_cloud_vision"

    @property
    def provider_name(self) -> str:
        return "National Agronomic Diagnostic Cloud Service"

    def is_available(self) -> bool:
        return bool(self.endpoint_url and urlsplit(self.endpoint_url).scheme == "https")

    def predict(self, image_bytes, crop_hint=None, symptoms_description=None):
        if not self.is_available():
            return unassessed("PROVIDER_UNAVAILABLE")
        headers = {"Authorization": f"Bearer {self.api_key}"} if self.api_key else {}
        try:
            buffer = BytesIO()
            decode_image(image_bytes).save(buffer, format="JPEG", quality=90)
            response = httpx.post(
                self.endpoint_url, headers=headers, timeout=12,
                files={"file": ("leaf.jpg", buffer.getvalue(), "image/jpeg")},
                data={"crop_hint": crop_hint or "", "symptoms": symptoms_description or ""},
            )
            response.raise_for_status()
            data = response.json()
            status = data["status"]
            if status in {"REVIEW_REQUIRED", "UNSUPPORTED_CROP", "MODEL_NOT_DEPLOYED"}:
                return unassessed(status)
            confidence = float(data["confidence"])
            if (
                status != "ASSESSED" or not math.isfinite(confidence) or not 0 <= confidence <= 1
                or data.get("is_synthetic") or not all(
                    isinstance(data.get(key), str) and data[key] for key in ("crop", "condition", "model_version")
                )
            ):
                return unassessed("PROVIDER_UNAVAILABLE")
        except (httpx.HTTPError, ValueError, TypeError, KeyError):
            return unassessed("PROVIDER_UNAVAILABLE")
        if confidence < 0.7:
            return unassessed("REVIEW_REQUIRED")
        return {
            **{key: data[key] for key in ("crop", "condition", "model_version")},
            "status": "ASSESSED", "diagnosis_status": "SCREENING_COMPLETED",
            "confidence": confidence, "model_deployed": True, "severity": None, "is_synthetic": False,
        }


def get_disease_provider(provider_type: str = "auto", allow_demo: bool = False) -> DiseaseDiagnosticProvider:
    """Factory resolver for disease diagnostic providers."""
    p_type = provider_type.lower()
    if p_type == "external" or (p_type == "auto" and os.getenv("DISEASE_MODEL_ENDPOINT")):
        return ExternalModelProvider()
    return LocalVisionModelProvider()


# ── IMAGE VALIDATION & SECURITY (Requirements 9, 25) ─────────────────────────

def validate_image_payload(
    filename: str,
    file_bytes: bytes
) -> Dict[str, Any]:
    """
    Validates uploaded image against strict security and format constraints:
    - Path traversal sanitation on filename
    - Supported extensions (.jpg, .jpeg, .png, .webp)
    - Size bounds (1KB to 10MB)
    - Magic bytes header inspection
    """
    # 1. Path traversal and sanitization
    clean_name = os.path.basename(filename)
    if ".." in filename or "/" in filename or "\\" in filename:
        return {"valid": False, "error": "Invalid filename path traversal attempt."}

    ext = os.path.splitext(clean_name.lower())[1]
    if ext not in ALLOWED_EXTENSIONS:
        return {
            "valid": False,
            "error": f"Unsupported image format or extension '{ext}'. Allowed formats: {', '.join(sorted(ALLOWED_EXTENSIONS))}"
        }

    # 2. Size bounds
    size = len(file_bytes)
    if size < MIN_IMAGE_SIZE_BYTES:
        return {
            "valid": False,
            "error": f"Image payload too small or empty ({size} bytes). Minimum size is {MIN_IMAGE_SIZE_BYTES} bytes."
        }
    if size > MAX_IMAGE_SIZE_BYTES:
        return {
            "valid": False,
            "error": f"Image payload exceeds maximum limit of 10 MB ({size / (1024*1024):.1f} MB)."
        }

    # 3. Magic byte signature verification
    is_valid_magic = False
    if ext in [".jpg", ".jpeg"] and file_bytes.startswith(MAGIC_BYTES["JPEG"]):
        is_valid_magic = True
    elif ext == ".png" and file_bytes.startswith(MAGIC_BYTES["PNG"]):
        is_valid_magic = True
    elif ext == ".webp" and file_bytes.startswith(MAGIC_BYTES["WEBP"]):
        is_valid_magic = True

    if not is_valid_magic:
        return {
            "valid": False,
            "error": f"File content does not match reported extension '{ext}'. Magic byte signature invalid."
        }

    return {
        "valid": True,
        "filename": clean_name,
        "format": ext.replace(".", "").upper(),
        "size_bytes": size
    }


# ── DISEASE ADVISORY GENERATOR (Requirement 10) ──────────────────────────────

def generate_disease_advisory(diagnostic_result: Dict[str, Any]) -> Dict[str, Any]:
    """
    Converts diagnostic result into responsible agronomic advisory.
    Rule: Never recommend toxic chemical dosages without verified laboratory confirmation.
    """
    if diagnostic_result.get("status") != "ASSESSED" or not diagnostic_result.get("condition"):
        return {
            "advisory_status": "NO_ACTIVE_DIAGNOSIS",
            "guidance": "No active foliar diagnostic screening performed. Regular field scouting recommended.",
            "limitations": diagnostic_result.get("limitations", [])
        }

    condition = diagnostic_result.get("condition", "Foliar Anomaly")
    conf = float(diagnostic_result.get("confidence", 0.0))
    crop = diagnostic_result.get("crop", "Target Crop")

    reference = reference_for(crop, condition)
    if condition.casefold() == "healthy":
        return {
            "advisory_status": "ROUTINE_SCOUTING",
            "guidance": "Continue routine scouting and inspect additional plants if symptoms are visible.",
            "referral": KVK_DIRECTORY,
        }

    # Legacy callers may supply an unfiltered prediction.
    if conf < 0.70:
        triage = "REVIEW_REQUIRED"
        guidance = (
            f"Foliar symptoms on {crop} resemble {condition}, but AI screening confidence is below threshold ({conf*100:.0f}% < 70%). "
            "Do NOT apply chemical fungicides. Inspect underleaf surfaces for sucking pests and monitor disease progression over next 48-72 hours."
        )
    else:
        triage = "SCREENING_COMPLETED"
        guidance = (
            f"Preliminary screening suggests {condition}. Inspect nearby plants and share photos with your local extension officer."
        )

    return {
        "advisory_status": triage,
        "condition": condition,
        "screening_confidence": f"{conf*100:.1f}%",
        "guidance": guidance,
        "actionable_guidance": [guidance],
        "reference": reference,
        "referral": KVK_DIRECTORY,
        "next_inspection": "48 to 72 hours post-field-scouting",
        "cultural_management": [
            "Maintain optimal plant spacing to promote canopy airflow and reduce relative humidity in microclimate.",
            "Avoid overhead sprinkler irrigation which splashes fungal spores across leaf surfaces; switch to furrow or drip.",
            "Inspect nearby plants for similar symptoms and record which parts of the field are affected."
        ],
        "chemical_pesticide_notice": (
            "Responsible AI Safety Policy: AgriN strictly prohibits unverified synthetic chemical pesticide recommendations. "
            "Consult the nearest Krishi Vigyan Kendra (KVK) or State Agricultural Department officer for approved regulatory dosage schedules."
        ),
        "limitations": [
            "AI visual diagnosis represents preliminary screening and cannot replace microscopic laboratory spore isolation.",
            "Abiotic stresses (e.g. potassium deficiency or ozone injury) can mimic foliar fungal necrotic spots."
        ]
    }


# ── MAIN DIAGNOSTIC WORKFLOW ─────────────────────────────────────────────────

def diagnose_crop_image(
    image_bytes: bytes,
    filename: str,
    crop: Optional[str] = None,
    symptoms_description: Optional[str] = None,
    farm_id: Optional[str] = None,
    allow_demo: bool = False,
    task: str = "disease",
) -> Dict[str, Any]:
    """
    Standard entrypoint for crop disease image diagnostics with validation, provider routing,
    and responsible agronomic guidance.
    """
    # 1. Validation
    val_res = validate_image_payload(filename, image_bytes)
    if not val_res.get("valid"):
        return {
            "status": "VALIDATION_FAILED",
            "diagnosis_status": "REJECTED",
            "error": val_res.get("error"),
            "checked_at": datetime.now(timezone.utc).isoformat()
        }

    try:
        quality = image_quality(decode_image(image_bytes))
    except InvalidImage as error:
        return {"status": "INVALID_IMAGE", "diagnosis_status": "REJECTED", "error": str(error)}

    provider = LocalVisionModelProvider(task) if task == "crop" else get_disease_provider(allow_demo=allow_demo)

    # 3. Model inference
    if quality["issues"] and provider.is_available():
        pred = {**unassessed("REVIEW_REQUIRED"), "reason_code": "IMAGE_QUALITY"}
    else:
        pred = provider.predict(image_bytes=image_bytes, crop_hint=crop, symptoms_description=symptoms_description)

    # 4. Responsible advisory generation
    advisory = generate_disease_advisory(pred)

    return {
        "status": pred.get("status", "ASSESSED"),
        "diagnosis_status": pred.get("diagnosis_status", "NOT_ASSESSED"),
        "crop": pred.get("crop", crop or "Unspecified"),
        "condition": pred.get("condition"),
        "diagnosis": pred.get("condition"),
        "confidence": pred.get("confidence", 0.0),
        "model_version": pred.get("model_version"),
        "scientific_name": pred.get("scientific_name"),
        "top_predictions": pred.get("top_predictions", []),
        "severity": None,
        "image_quality": quality,
        "model_deployed": pred.get("model_deployed", False),
        "recommended_action": pred.get("recommended_action"),
        "limitations": pred.get("limitations", []),
        "explainability": {
            "reason": "Responsible AI screening uses the configured model and abstains when a result is unavailable or uncertain."
        },
        "farm_id": farm_id,
        "filename": val_res.get("filename"),
        "image_metadata": {
            "format": val_res.get("format"),
            "size_bytes": val_res.get("size_bytes")
        },
        "diagnostic_result": pred,
        "agronomic_advisory": advisory,
        "evaluated_at": datetime.now(timezone.utc).isoformat()
    }
