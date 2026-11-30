"""Capability-protected field workspace and observation timeline."""

from datetime import datetime, timedelta, timezone
from typing import Literal

import httpx
import math
from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field as Bound
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.database.db import get_db
from backend.app.database.field_models import CropScan, FieldEvent, IrrigationRecommendation
from backend.app.database.iot_models import Device, Field, TelemetryRecord
from backend.app.models.iot_schemas import FieldResponse
from backend.app.services.iot_service import verify_field_access
from backend.app.services.irrigation_intelligence import calculate_field_water_balance
from backend.app.services.regenerative_advisor import advise_regenerative_practices

router = APIRouter()


def get_private_field(
    field_id: str,
    token: str | None = Header(default=None, alias="X-Field-Token"),
    db: Session = Depends(get_db),
) -> Field:
    return verify_field_access(db.get(Field, field_id), token)


def private_field_telemetry(db: Session, field_id: str):
    statement = select(TelemetryRecord, Device.hardware_profile).join(
        Device, Device.device_id == TelemetryRecord.device_id
    ).where(TelemetryRecord.field_id == field_id, Device.field_id == field_id).order_by(
        TelemetryRecord.timestamp.desc()
    ).limit(120)
    records = []
    for record, profile in db.execute(statement):
        simulated = "wokwi" in (profile or "").casefold()
        readings = [row for row in record.measurements or [] if row.get("data_source") == (
            "SYNTHETIC" if simulated else "SENSOR_MEASURED"
        )]
        if readings:
            records.append({
                "timestamp": utc_iso(record.timestamp), "device_id": record.device_id,
                "kind": "simulation" if simulated else "sensor", "measurements": readings,
            })
    return records


def utc_iso(dt):
    return (dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)).isoformat()


def scan_view(scan):
    return {
        "scan_id": scan.id, "field_id": scan.field_id, "farm_id": scan.farm_id,
        "created_at": utc_iso(scan.created_at), "result": scan.result,
    }


def event_view(event):
    return {
        "id": event.id, "kind": event.kind, "notes": event.notes,
        "amount": event.amount, "timestamp": utc_iso(event.occurred_at), "source": "FARMER_ENTERED",
    }


@router.get("/field-workspaces/{field_id}")
def workspace(field: Field = Depends(get_private_field), db: Session = Depends(get_db)):
    devices = db.scalars(select(Device).where(Device.field_id == field.field_id)).all()
    scans = db.scalars(select(CropScan).where(CropScan.field_id == field.field_id).order_by(CropScan.created_at.desc()).limit(100)).all()
    events = db.scalars(select(FieldEvent).where(FieldEvent.field_id == field.field_id).order_by(FieldEvent.occurred_at.desc()).limit(100)).all()
    telemetry = private_field_telemetry(db, field.field_id)
    carbon = next((entry for entry in events if entry.kind == "soil_organic_carbon"), None)
    physical = next((entry for entry in telemetry if entry["kind"] == "sensor"), None)
    ph = next((row["calibrated_value"] for row in (physical or {}).get("measurements", []) if
               row.get("sensor_type") == "SOIL_PH" and row.get("quality") == "GOOD"
               and row.get("is_valid") and row.get("calibrated_value") is not None), None)
    last_irrigation = db.scalars(select(IrrigationRecommendation).where(
        IrrigationRecommendation.field_id == field.field_id
    ).order_by(IrrigationRecommendation.created_at.desc()).limit(1)).first()
    advice = advise_regenerative_practices({
        "soil_type": field.soil_type, "OC": carbon.amount if carbon else None, "pH": ph,
        "latitude": field.location_lat, "irrigation_available": field.irrigation_type,
    }, current_crop=field.current_crop)
    return {
        "field": FieldResponse.model_validate(field).model_dump() | {
            "current_crop": field.current_crop,
            "growth_stage": field.growth_stage,
            "boundary_geojson": field.boundary_geojson,
        },
        "devices": [{"device_id": device.device_id, "name": device.name, "profile": device.hardware_profile} for device in devices],
        "telemetry": telemetry,
        "evidence": {
            "soil_timestamp": physical["timestamp"] if physical else None,
            "latest_crop_scan": scan_view(scans[0]) if scans else None,
            "soil_organic_carbon": event_view(carbon) if carbon else None,
            "latest_irrigation": (last_irrigation.result | {"timestamp": utc_iso(last_irrigation.created_at)}) if last_irrigation else None,
        },
        "regenerative": advice.get("recommendations", []),
        "scans": [scan_view(scan) for scan in scans],
        "events": [event_view(event) for event in events],
    }


@router.get("/farms/{farm_id}/devices")
def list_farm_devices(farm_id: str, field: Field = Depends(get_private_field), db: Session = Depends(get_db)):
    if field.farm_id != farm_id:
        raise HTTPException(403, "Field does not belong to this farm")
    return [
        {"device_id": device.device_id, "field_id": device.field_id, "name": device.name, "profile": device.hardware_profile}
        for device in db.scalars(select(Device).where(Device.field_id == field.field_id))
    ]


class NewEvent(BaseModel):
    kind: Literal["irrigation", "rainfall", "soil_treatment", "regenerative", "soil_organic_carbon", "observation"]
    notes: str | None = Bound(None, max_length=2000)
    amount: float | None = Bound(None, ge=0, allow_inf_nan=False)
    occurred_at: datetime | None = None


@router.post("/field-workspaces/{field_id}/events", status_code=201)
def add_event(event: NewEvent, field: Field = Depends(get_private_field), db: Session = Depends(get_db)):
    values = event.model_dump(exclude_none=True)
    if event.occurred_at:
        if event.occurred_at.tzinfo is None:
            raise HTTPException(422, "Use a timezone-aware event timestamp")
        values["occurred_at"] = event.occurred_at.astimezone(timezone.utc)
    if event.kind == "soil_organic_carbon" and (event.amount is None or event.amount > 100):
        raise HTTPException(422, "Soil organic carbon requires a laboratory or field-entered percentage")
    entry = FieldEvent(field_id=field.field_id, **values)
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return event_view(entry)


class IrrigationInputs(BaseModel):
    crop_coefficient: float | None = Bound(None, gt=0, le=2)
    effective_rain_fraction: float | None = Bound(None, ge=0, le=1)
    application_efficiency: float | None = Bound(None, gt=0, le=1)


@router.post("/field-workspaces/{field_id}/irrigation")
def irrigation(inputs: IrrigationInputs, field: Field = Depends(get_private_field), db: Session = Depends(get_db)):
    moisture = None
    cutoff = datetime.now(timezone.utc) - timedelta(hours=24)
    for row in private_field_telemetry(db, field.field_id):
        if row["kind"] != "sensor" or datetime.fromisoformat(row["timestamp"]) < cutoff:
            continue
        reading = next((
            reading for reading in row["measurements"] if
            reading.get("sensor_type") == "SOIL_MOISTURE" and reading.get("is_valid") and reading.get("quality") == "GOOD"
        ), None)
        if reading and reading.get("calibrated_value") is not None:
            moisture = reading["calibrated_value"]
            break
    et0, rain, forecast_dates = None, None, None
    if field.location_lat is not None and field.location_lon is not None:
        try:
            response = httpx.get("https://api.open-meteo.com/v1/forecast", timeout=5, params={
                "latitude": field.location_lat, "longitude": field.location_lon, "daily":
                "et0_fao_evapotranspiration,precipitation_sum", "timezone": "auto", "forecast_days": 2,
            })
            response.raise_for_status()
            daily = response.json()["daily"]
            if len(daily["time"]) == 2:
                et0, rain = sum(daily["et0_fao_evapotranspiration"]), sum(daily["precipitation_sum"])
                if not all(math.isfinite(value) and value >= 0 for value in (et0, rain)):
                    et0, rain = None, None
                else:
                    forecast_dates = daily["time"]
        except (httpx.HTTPError, KeyError, ValueError, TypeError):
            pass
    result = calculate_field_water_balance(
        moisture=moisture, soil_type=field.soil_type, et0_mm=et0, rainfall_mm=rain,
        kc=inputs.crop_coefficient if field.current_crop and field.growth_stage else None,
        effective_fraction=inputs.effective_rain_fraction, efficiency=inputs.application_efficiency,
        hectares=field.area_hectares,
    )
    result |= {
        "crop": field.current_crop, "growth_stage": field.growth_stage,
        "irrigation_method": field.irrigation_type, "forecast_dates": forecast_dates,
    }
    if result["status"] != "INSUFFICIENT_DATA":
        db.add(IrrigationRecommendation(field_id=field.field_id, result=result))
        db.commit()
    return result
