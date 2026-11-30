"""Field workspace persistence. Crop scan records contain metadata only."""

from datetime import datetime, timezone
import uuid

from sqlalchemy import DateTime, Float, ForeignKey, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.database.db import Base


def new_id():
    return str(uuid.uuid4())


def utc_now():
    return datetime.now(timezone.utc)


class FieldEvent(Base):
    __tablename__ = "field_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    field_id: Mapped[str] = mapped_column(ForeignKey("iot_fields.field_id"), index=True)
    kind: Mapped[str] = mapped_column(String(32))
    notes: Mapped[str | None] = mapped_column(Text)
    amount: Mapped[float | None] = mapped_column(Float)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, index=True)


class CropScan(Base):
    __tablename__ = "vision_scans"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    field_id: Mapped[str] = mapped_column(ForeignKey("iot_fields.field_id"), index=True)
    farm_id: Mapped[str] = mapped_column(String(36), index=True)
    result: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, index=True)


class ScanFeedback(Base):
    __tablename__ = "vision_scan_feedback"

    scan_id: Mapped[str] = mapped_column(ForeignKey("vision_scans.id", ondelete="CASCADE"), primary_key=True)
    assessment: Mapped[str] = mapped_column(String(30))
    notes: Mapped[str | None] = mapped_column(Text)


class IrrigationRecommendation(Base):
    __tablename__ = "field_irrigation_recommendations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    field_id: Mapped[str] = mapped_column(ForeignKey("iot_fields.field_id"), index=True)
    result: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, index=True)
