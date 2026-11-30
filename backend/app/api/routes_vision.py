"""Stateless crop-image screening. Uploaded bytes are processed in memory."""

from functools import partial
from typing import Literal
from uuid import UUID

from anyio import CapacityLimiter, to_thread
from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field as Bound
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.app.api.routes_fields_v3 import get_private_field, scan_view
from backend.app.database.db import SessionLocal, get_db
from backend.app.database.field_models import CropScan, ScanFeedback
from backend.app.database.iot_models import Field
from backend.app.services.iot_service import verify_field_access

from backend.app.services.disease_service import MAX_IMAGE_SIZE_BYTES, diagnose_crop_image
from backend.app.services.vision_model import ModelUnavailable, get_classifier, model_catalogue

router = APIRouter()
inference_limit = CapacityLimiter(2)


async def screen_upload(file, crop=None, symptoms=None, farm_id=None, allow_demo=False, task="disease"):
    data = await file.read(MAX_IMAGE_SIZE_BYTES + 1)
    return await to_thread.run_sync(
        partial(diagnose_crop_image, data, file.filename or "leaf.jpg", crop, symptoms, farm_id, allow_demo, task),
        limiter=inference_limit,
    )


async def screen(file, task, crop=None):
    result = await screen_upload(file, task=task, crop=crop)
    status = result["status"]
    if result.get("error", "").startswith("Image payload exceeds"):
        return JSONResponse({**result, "status": "INVALID_IMAGE"}, status_code=413)
    if status in {"INVALID_IMAGE", "VALIDATION_FAILED"}:
        return JSONResponse({**result, "status": "INVALID_IMAGE"}, status_code=422)
    if status in {"MODEL_NOT_DEPLOYED", "PROVIDER_UNAVAILABLE"}:
        return JSONResponse(result, status_code=503)
    return result


@router.post("/vision/identify")
async def identify(file: UploadFile = File(...)):
    return await screen(file, "crop")


@router.post("/vision/analyze")
async def analyze(file: UploadFile = File(...), crop_hint: str | None = Form(None)):
    return await screen(file, "disease", crop_hint)


@router.get("/vision/models")
def list_models():
    return model_catalogue()


@router.get("/vision/supported-crops")
def supported_crops():
    return {model["task"]: model.get("crops", []) for model in model_catalogue()}


def downloadable_crop():
    try:
        model = get_classifier("crop")
    except (FileNotFoundError, ModelUnavailable) as error:
        raise HTTPException(503, "The crop model is unavailable") from error
    if model.path.stat().st_size > 64 * 1024**2:
        raise HTTPException(422, "The crop model is too large for browser download")
    return model


@router.get("/vision/models/crop/offline")
def offline_crop_manifest():
    model = downloadable_crop()
    return {
        **{key: model.manifest[key] for key in ("version", "input_size", "labels", "temperature", "threshold", "mean", "std", "sha256")},
        "size_bytes": model.path.stat().st_size,
    }


@router.get("/vision/models/crop/offline/{checksum}")
def offline_crop_download(checksum: str):
    model = downloadable_crop()
    if checksum != model.manifest["sha256"]:
        raise HTTPException(404, "This crop model version is unavailable")
    return FileResponse(model.path, media_type="application/octet-stream", headers={"Cache-Control": "public, max-age=31536000, immutable"})


@router.post("/vision/scans", status_code=201)
async def save_scan(
    file: UploadFile = File(...),
    field_id: str = Form(...),
    request_id: UUID | None = Form(None),
    token: str | None = Header(default=None, alias="X-Field-Token"),
):
    record_id = str(request_id) if request_id else None

    def existing_result(db):
        record = db.get(CropScan, record_id) if record_id else None
        if record and record.field_id != field_id:
            raise HTTPException(409, "That request ID is already in use")
        return scan_view(record) if record else None

    # Validate the capability in a short-lived session before running inference.
    def lookup():
        with SessionLocal() as db:
            field = verify_field_access(db.get(Field, field_id), token)
            return field.farm_id, existing_result(db)

    farm_id, existing = await to_thread.run_sync(lookup)
    if existing:
        return existing
    result = await screen_upload(file)
    if result["status"] != "ASSESSED":
        return JSONResponse({"detail": "Only a completed screening can be saved", "status": result["status"]}, status_code=422)
    record_data = {key: result[key] for key in (
        "status", "crop", "condition", "confidence", "model_version", "severity", "image_quality",
    )}

    def persist():
        with SessionLocal() as db:
            verify_field_access(db.get(Field, field_id), token)
            scan = CropScan(id=record_id, field_id=field_id, farm_id=farm_id, result=record_data)
            db.add(scan)
            try:
                db.commit()
            except IntegrityError:
                db.rollback()
                if duplicate := existing_result(db):
                    return duplicate
                raise
            db.refresh(scan)
            return scan_view(scan)

    return await to_thread.run_sync(persist)


def private_scan(
    scan_id: str,
    token: str | None = Header(default=None, alias="X-Field-Token"),
    db: Session = Depends(get_db),
):
    scan = db.get(CropScan, scan_id)
    if not scan:
        raise HTTPException(404, "Scan unavailable")
    verify_field_access(db.get(Field, scan.field_id), token)
    return scan


@router.get("/vision/scans/{scan_id}")
def get_scan(scan: CropScan = Depends(private_scan)):
    return scan_view(scan)


@router.get("/vision/history/{farm_id}")
def history(farm_id: str, field: Field = Depends(get_private_field), db: Session = Depends(get_db)):
    if field.farm_id != farm_id:
        raise HTTPException(403, "Field does not belong to this farm")
    scans = db.scalars(select(CropScan).where(CropScan.field_id == field.field_id).order_by(CropScan.created_at.desc()).limit(100))
    return [scan_view(scan) for scan in scans]


class Feedback(BaseModel):
    assessment: Literal["agrees", "disagrees", "uncertain"]
    notes: str | None = Bound(None, max_length=2000)


@router.post("/vision/scans/{scan_id}/feedback")
def feedback(payload: Feedback, scan: CropScan = Depends(private_scan), db: Session = Depends(get_db)):
    db.merge(ScanFeedback(scan_id=scan.id, **payload.model_dump()))
    db.commit()
    return {"status": "saved"}


@router.delete("/vision/scans/{scan_id}", status_code=204)
def delete_scan(scan: CropScan = Depends(private_scan), db: Session = Depends(get_db)):
    feedback_row = db.get(ScanFeedback, scan.id)
    if feedback_row:
        db.delete(feedback_row)
        db.flush()
    db.delete(scan)
    db.commit()
