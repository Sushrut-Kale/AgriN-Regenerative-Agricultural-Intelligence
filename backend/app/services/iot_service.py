"""
AgriN — IoT Service Layer
==========================
Business logic for device management, telemetry ingestion, heartbeat
processing, and farm field CRUD.

This layer is DB-agnostic (receives a SQLAlchemy Session) and stateless;
all persistence is committed here.
"""

import hmac
from hashlib import sha256
import logging
import secrets
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from fastapi import HTTPException

from backend.app.database.iot_models import (
    Device, Field, SensorConfig, TelemetryRecord,
    SensorMeasurement, DeviceHeartbeat,
    DeviceStatusEnum, ProcessingStatusEnum, MeasurementQualityEnum
)
from backend.app.models.iot_schemas import (
    DeviceRegistrationRequest, DeviceRegistrationResponse,
    TelemetryIngestRequest, TelemetryIngestResponse,
    DeviceHeartbeatRequest, DeviceHeartbeatResponse,
    DeviceStatusResponse, DeviceStatusUpdateRequest,
    FieldCreateRequest, FieldResponse, FieldRegistrationResponse,
    TelemetryHistoryResponse, TelemetryRecordSchema,
    LatestTelemetryResponse, ProcessingStatus, DataSource,
)

logger = logging.getLogger(__name__)


# ── Field ──────────────────────────────────────────────────────────────────────

def create_field(db: Session, request: FieldCreateRequest) -> FieldRegistrationResponse:
    """Create a new agricultural field."""
    token = secrets.token_urlsafe(32)
    field = Field(
        farm_id         = request.farm_id,
        name            = request.name,
        area_hectares   = request.area_hectares,
        location_lat    = request.location_lat,
        location_lon    = request.location_lon,
        soil_type       = request.soil_type,
        irrigation_type = request.irrigation_type,
        current_crop = request.current_crop,
        growth_stage = request.growth_stage,
        boundary_geojson = request.boundary_geojson,
        access_key_hash = sha256(token.encode()).hexdigest(),
    )
    db.add(field)
    db.commit()
    db.refresh(field)
    logger.info("Created field %s for farm %s", field.field_id, field.farm_id)
    return FieldRegistrationResponse(**FieldResponse.model_validate(field).model_dump(), field_token=token)


def list_fields(db: Session, farm_id: str, token: str | None = None) -> List[FieldResponse]:
    """Return all fields for a given farm."""
    digest = sha256(token.encode()).hexdigest() if token else None
    fields = db.query(Field).filter(
        Field.farm_id == farm_id,
        Field.access_key_hash.is_(None) if digest is None else (
            Field.access_key_hash.is_(None) | (Field.access_key_hash == digest)
        ),
    ).all()
    return [FieldResponse.model_validate(f) for f in fields]


# ── Device Registration ────────────────────────────────────────────────────────

def register_device(db: Session, request: DeviceRegistrationRequest, field_token: str | None = None) -> DeviceRegistrationResponse:
    """
    Register a new IoT device.
    If a device with the same farm_id + name already exists and is inactive,
    it is re-activated rather than duplicated.
    """
    # Validate field_id if supplied
    if request.field_id:
        field = db.query(Field).filter(Field.field_id == request.field_id).first()
        if not field:
            raise HTTPException(status_code=404, detail=f"Field {request.field_id} not found")

        if field.farm_id != request.farm_id:
            raise HTTPException(status_code=403, detail="Field does not belong to the device farm")
        if field.access_key_hash:
            verify_field_access(field, field_token)

    api_key_gen = f"agrin_dev_{secrets.token_hex(20)}"
    device = Device(
        farm_id          = request.farm_id,
        field_id         = request.field_id,
        name             = request.name,
        description      = request.description,
        firmware_version = request.firmware_version,
        hardware_profile = request.hardware_profile,
        api_key          = sha256(api_key_gen.encode()).hexdigest(),
        wifi_ssid        = request.wifi_ssid,
        ip_address       = request.ip_address,
        is_active        = True,
        status           = DeviceStatusEnum.UNREGISTERED,
    )
    db.add(device)
    db.commit()
    db.refresh(device)
    logger.info("Registered device %s (%s) for farm %s", device.device_id, device.name, device.farm_id)

    return DeviceRegistrationResponse(
        device_id  = device.device_id,
        farm_id    = device.farm_id,
        field_id   = device.field_id,
        name       = device.name,
        status     = device.status,
        api_key    = api_key_gen,
        created_at = device.created_at,
    )


def get_device_status(db: Session, device_id: str) -> DeviceStatusResponse:
    """Return full device health/status report."""
    device = _get_device_or_404(db, device_id)
    sensor_count = db.query(SensorConfig).filter(
        SensorConfig.device_id == device_id,
        SensorConfig.is_active == True
    ).count()

    heartbeat = db.query(DeviceHeartbeat.timestamp).filter_by(device_id=device_id).order_by(
        DeviceHeartbeat.timestamp.desc()
    ).first()
    status = device.status
    if device.is_active and device.last_seen_at:
        age = (datetime.now(timezone.utc) - _as_utc(device.last_seen_at)).total_seconds()
        if status in (DeviceStatusEnum.ONLINE, DeviceStatusEnum.OFFLINE):
            status = DeviceStatusEnum.OFFLINE if age > 90 else DeviceStatusEnum.ONLINE

    return DeviceStatusResponse(
        device_id        = device.device_id,
        farm_id          = device.farm_id,
        field_id         = device.field_id,
        name             = device.name,
        status           = device.status,
        is_active        = device.is_active,
        firmware_version = device.firmware_version,
        hardware_profile = device.hardware_profile,
        ip_address       = device.ip_address,
        battery_voltage  = device.battery_voltage,
        battery_percent  = device.battery_percent,
        signal_rssi      = device.signal_rssi,
        signal_quality   = device.signal_quality,
        created_at       = device.created_at,
        last_seen_at     = device.last_seen_at,
        sensor_count     = sensor_count,
    )


def update_device_status(
    db: Session,
    device_id: str,
    request: DeviceStatusUpdateRequest,
    device_token: Optional[str] = None,
) -> DeviceStatusResponse:
    """Update device status and optional metadata (requires valid device token)."""
    device = _get_device_or_404(db, device_id)
    _verify_device_token(device, device_token)
    device.status = request.status.value
    if request.is_active is not None:
        device.is_active = request.is_active
    if request.firmware_version is not None:
        device.firmware_version = request.firmware_version
    if request.ip_address is not None:
        device.ip_address = request.ip_address
    db.commit()
    db.refresh(device)
    return get_device_status(db, device_id)


def list_device_sensors(db: Session, device_id: str):
    """Return all sensor configs for a device."""
    _get_device_or_404(db, device_id)
    return db.query(SensorConfig).filter(SensorConfig.device_id == device_id).all()


# ── Heartbeat ──────────────────────────────────────────────────────────────────

def process_heartbeat(
    db: Session,
    device_id: str,
    request: DeviceHeartbeatRequest,
    device_token: Optional[str] = None,
) -> DeviceHeartbeatResponse:
    """
    Record heartbeat, update device last_seen_at and diagnostics.
    Transition OFFLINE device → ONLINE when heartbeat arrives.
    Requires valid X-Device-Token matching registered device api_key.
    """
    device = _get_device_or_404(db, device_id)
    _verify_device_token(device, device_token)

    if not device.is_active:
        raise HTTPException(status_code=403, detail="Device is deactivated")
    ts = _validate_timestamp(request.timestamp) if request.timestamp else datetime.now(timezone.utc)
    ts = ts.replace(tzinfo=None)

    hb = DeviceHeartbeat(
        device_id         = device_id,
        timestamp         = ts,
        battery_voltage   = request.battery_voltage,
        signal_rssi       = request.signal_rssi,
        firmware_version  = request.firmware_version,
        uptime_seconds    = request.uptime_seconds,
        free_memory_bytes = request.free_memory_bytes,
        sensor_status     = request.sensor_status,
    )
    db.add(hb)

    # Update device diagnostics
    device.last_seen_at    = max(ts, device.last_seen_at or ts)
    device.battery_voltage = request.battery_voltage or device.battery_voltage
    if request.battery_percent is not None:
        device.battery_percent = request.battery_percent
    device.signal_rssi     = request.signal_rssi or device.signal_rssi
    if request.firmware_version:
        device.firmware_version = request.firmware_version

    # Auto-transition status
    if device.status in (DeviceStatusEnum.OFFLINE, DeviceStatusEnum.UNREGISTERED):
        device.status = DeviceStatusEnum.ONLINE

    db.commit()
    db.refresh(hb)
    logger.debug("Heartbeat from device %s at %s", device_id, ts)

    return DeviceHeartbeatResponse(
        heartbeat_id = hb.heartbeat_id,
        device_id    = device_id,
        timestamp    = ts,
    )


# ── Telemetry Ingestion ────────────────────────────────────────────────────────

def ingest_telemetry(
    db: Session,
    payload: TelemetryIngestRequest,
    device_token: Optional[str] = None,
) -> TelemetryIngestResponse:
    """
    Validate, authenticate, deduplicate, persist telemetry, and trigger downstream intelligence.

    Returns DUPLICATE status if the same payload_hash already exists.
    """
    device = _get_device_or_404(db, payload.device_id)
    _verify_device_token(device, device_token)

    if not device.is_active:
        raise HTTPException(
            status_code=403,
            detail=f"Device {payload.device_id} is deactivated and cannot ingest telemetry."
        )

    # Security: Verify farm_id ownership
    if payload.farm_id and payload.farm_id != device.farm_id:
        logger.warning(
            "Security alert: Telemetry farm_id '%s' does not match device farm_id '%s'",
            payload.farm_id, device.farm_id
        )
        raise HTTPException(
            status_code=403,
            detail=f"Security violation: Payload farm_id '{payload.farm_id}' does not match registered device farm_id."
        )

    if payload.field_id and payload.field_id != device.field_id:
        field = db.get(Field, payload.field_id)
        if not field or field.access_key_hash or field.farm_id != device.farm_id or device.field_id:
            raise HTTPException(status_code=403, detail="Field does not match the registered device farm or field")

    timestamp = _validate_timestamp(payload.timestamp)
    for measurement in payload.measurements:
        if measurement.timestamp:
            _validate_timestamp(measurement.timestamp)

    simulation = "wokwi" in (device.hardware_profile or "").casefold()
    sources = {measurement.data_source for measurement in payload.measurements}
    if simulation and sources - {DataSource.SYNTHETIC, DataSource.UNAVAILABLE}:
        raise HTTPException(status_code=422, detail="Wokwi devices can only submit simulated or unavailable readings")
    if not simulation and DataSource.SYNTHETIC in sources:
        raise HTTPException(status_code=422, detail="Register a WOKWI_SIMULATION device for synthetic readings")

    payload_hash = payload.compute_hash()
    existing = db.query(TelemetryRecord).filter_by(payload_hash=payload_hash).first()
    if existing:
        return _duplicate_response(existing)

    diag_dict = payload.device_diagnostics.model_dump() if payload.device_diagnostics else None
    meas_list = [m.model_dump(mode="json") for m in payload.measurements]

    record = TelemetryRecord(
        device_id          = payload.device_id,
        farm_id            = payload.farm_id,
        field_id           = payload.field_id or device.field_id,
        timestamp          = timestamp.replace(tzinfo=None),
        payload_hash       = payload_hash,
        firmware_version   = payload.firmware_version,
        sequence_number    = payload.sequence_number,
        measurements       = meas_list,
        device_diagnostics = diag_dict,
        processing_status  = ProcessingStatusEnum.PENDING,
    )
    db.add(record)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        existing = db.query(TelemetryRecord).filter_by(payload_hash=payload_hash).first()
        if existing:
            return _duplicate_response(existing)
        raise

    # Persist normalised SensorMeasurement rows
    saved = 0
    for m in payload.measurements:
        ts = _as_utc(m.timestamp or timestamp).replace(tzinfo=None)
        sm = SensorMeasurement(
            telemetry_id        = record.telemetry_id,
            device_id           = payload.device_id,
            sensor_type         = m.sensor_type.value,
            parameter_name      = m.parameter_name,
            raw_value           = m.raw_value,
            calibrated_value    = m.calibrated_value,
            unit                = m.unit,
            quality             = m.quality.value,
            data_source         = m.data_source.value,
            is_valid            = m.is_valid,
            error_code          = m.error_code,
            calibration_version = m.calibration_version,
            timestamp           = ts,
        )
        db.add(sm)
        saved += 1

    # Update device last_seen + diagnostics
    device.last_seen_at    = max(record.timestamp, device.last_seen_at or record.timestamp)
    device.firmware_version = payload.firmware_version or device.firmware_version
    if diag_dict:
        device.battery_voltage = diag_dict.get("battery_voltage", device.battery_voltage)
        device.battery_percent = diag_dict.get("battery_percent", device.battery_percent)
        device.signal_rssi     = diag_dict.get("signal_rssi", device.signal_rssi)
        device.signal_quality  = diag_dict.get("signal_quality", device.signal_quality)
    if device.status in (DeviceStatusEnum.OFFLINE, DeviceStatusEnum.UNREGISTERED):
        device.status = DeviceStatusEnum.ONLINE

    record.processing_status = ProcessingStatusEnum.PROCESSED
    db.commit()
    db.refresh(record)
    logger.info(
        "Ingested telemetry %s from device %s — %d measurements",
        record.telemetry_id, payload.device_id, saved
    )

    # TODO: trigger intelligence pipeline (Phase 02)

    return TelemetryIngestResponse(
        telemetry_id       = record.telemetry_id,
        device_id          = payload.device_id,
        status             = ProcessingStatus.PROCESSED,
        measurements_saved = saved,
        duplicate          = False,
        message            = "Telemetry ingested and processed",
    )


def get_telemetry_history(
    db: Session,
    device_id: str,
    page: int = 1,
    page_size: int = 20,
) -> TelemetryHistoryResponse:
    """Paginated telemetry history for a device."""
    _get_device_or_404(db, device_id)
    q = (
        db.query(TelemetryRecord)
        .filter(TelemetryRecord.device_id == device_id)
        .order_by(TelemetryRecord.timestamp.desc())
    )
    total = q.count()
    records = q.offset((page - 1) * page_size).limit(page_size).all()
    return TelemetryHistoryResponse(
        device_id = device_id,
        total     = total,
        page      = page,
        page_size = page_size,
        records   = [TelemetryRecordSchema.model_validate(r) for r in records],
    )


def get_latest_telemetry(db: Session, device_id: str) -> LatestTelemetryResponse:
    """Return the most recent valid telemetry record for a device."""
    _get_device_or_404(db, device_id)
    record = (
        db.query(TelemetryRecord)
        .filter(
            TelemetryRecord.device_id == device_id,
            TelemetryRecord.processing_status == ProcessingStatusEnum.PROCESSED,
        )
        .order_by(TelemetryRecord.timestamp.desc())
        .first()
    )
    if not record:
        return LatestTelemetryResponse(
            device_id    = device_id,
            telemetry_id = None,
            timestamp    = None,
            measurements = None,
            device_diagnostics = None,
            message      = "No processed telemetry found",
        )
    return LatestTelemetryResponse(
        device_id          = device_id,
        telemetry_id       = record.telemetry_id,
        timestamp          = _as_utc(record.timestamp),
        measurements       = record.measurements,
        device_diagnostics = record.device_diagnostics,
    )


# ── Internal helpers ───────────────────────────────────────────────────────────

def _as_utc(value: datetime) -> datetime:
    return value.astimezone(timezone.utc) if value.tzinfo else value.replace(tzinfo=timezone.utc)


def _validate_timestamp(value: datetime) -> datetime:
    timestamp = _as_utc(value)
    age = (datetime.now(timezone.utc) - timestamp).total_seconds()
    if age < -900 or age > 86400:
        raise HTTPException(status_code=422, detail="Device timestamp is outside the accepted UTC window")
    return timestamp


def _duplicate_response(record: TelemetryRecord) -> TelemetryIngestResponse:
    return TelemetryIngestResponse(
        telemetry_id=record.telemetry_id,
        device_id=record.device_id,
        status=ProcessingStatus.DUPLICATE,
        measurements_saved=0,
        duplicate=True,
        message="Duplicate payload already ingested",
    )


def verify_field_access(field: Field | None, token: str | None) -> Field:
    if not field or not field.access_key_hash or not token or not hmac.compare_digest(
        field.access_key_hash, sha256(token.encode()).hexdigest()
    ):
        raise HTTPException(status_code=401, detail="A valid field access key is required")
    return field


def authorize_device_read(db: Session, device_id: str, token: str | None) -> None:
    _verify_device_token(_get_device_or_404(db, device_id), token)


def _get_device_or_404(db: Session, device_id: str) -> Device:
    device = db.query(Device).filter(Device.device_id == device_id).first()
    if not device:
        raise HTTPException(status_code=404, detail=f"Device {device_id} not found")
    return device


def _verify_device_token(device: Device, supplied_token: Optional[str]) -> None:
    """Enforce X-Device-Token authentication against the device's registered api_key."""
    if not device.api_key:
        logger.warning("Device %s has no provisioned api_key; rejecting write operation.", device.device_id)
        raise HTTPException(
            status_code=401,
            detail="Device credentials not provisioned. Re-register device to obtain X-Device-Token."
        )
    token_bytes = supplied_token.strip().encode() if supplied_token else b""
    stored_key = device.api_key
    hashed = len(stored_key) == 64 and all(character in "0123456789abcdef" for character in stored_key)
    candidate = sha256(token_bytes).hexdigest().encode() if hashed else token_bytes
    if not token_bytes or not hmac.compare_digest(candidate, stored_key.encode()):
        logger.warning("Unauthorized IoT request for device %s (missing or invalid X-Device-Token).", device.device_id)
        raise HTTPException(
            status_code=401,
            detail="Unauthorized: Missing or invalid X-Device-Token header."
        )

    if "wokwi" in (device.hardware_profile or "").casefold():
        age = datetime.now(timezone.utc) - _as_utc(device.created_at)
        if age.total_seconds() > 86400:
            raise HTTPException(status_code=401, detail="Simulation token expired. Register a new Wokwi device.")
