import uuid
from datetime import datetime, timezone
from sqlalchemy import String, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from shared.database import Base


class LabResult(Base):
    __tablename__ = "lab_results"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: uuid.uuid4().hex)
    patient_id: Mapped[str] = mapped_column(String, index=True)
    test_name: Mapped[str] = mapped_column(String(200))
    result_value: Mapped[str] = mapped_column(String(100))
    unit: Mapped[str] = mapped_column(String(50))
    reference_range: Mapped[str] = mapped_column(String(100))
    status: Mapped[str] = mapped_column(String(20), default="pending")  # pending, completed, reviewed
    ordered_by: Mapped[str] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
