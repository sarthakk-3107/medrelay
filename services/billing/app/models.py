import uuid
from datetime import datetime, timezone
from sqlalchemy import String, DateTime, Float, Boolean
from sqlalchemy.orm import Mapped, mapped_column
from shared.database import Base


class InsuranceHold(Base):
    __tablename__ = "insurance_holds"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: uuid.uuid4().hex)
    patient_id: Mapped[str] = mapped_column(String, index=True)
    insurance_id: Mapped[str] = mapped_column(String(50))
    is_active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class Preauth(Base):
    __tablename__ = "preauths"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: uuid.uuid4().hex)
    patient_id: Mapped[str] = mapped_column(String, index=True)
    appointment_id: Mapped[str] = mapped_column(String)
    insurance_id: Mapped[str] = mapped_column(String(50))
    approved: Mapped[bool] = mapped_column(default=True)
    is_active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class Claim(Base):
    __tablename__ = "claims"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: uuid.uuid4().hex)
    patient_id: Mapped[str] = mapped_column(String, index=True)
    appointment_id: Mapped[str] = mapped_column(String)
    preauth_id: Mapped[str] = mapped_column(String)
    amount: Mapped[float] = mapped_column(Float)
    status: Mapped[str] = mapped_column(String(20), default="submitted")  # submitted, approved, denied
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
