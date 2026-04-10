from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from services.appointments.app.models import Appointment, SlotReservation


class AppointmentRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, **kwargs) -> Appointment:
        appt = Appointment(**kwargs)
        self.session.add(appt)
        await self.session.commit()
        await self.session.refresh(appt)
        return appt

    async def get_by_id(self, appointment_id: str) -> Appointment | None:
        result = await self.session.execute(
            select(Appointment).where(Appointment.id == appointment_id)
        )
        return result.scalar_one_or_none()

    async def list_by_patient(self, patient_id: str, limit: int = 20) -> list[Appointment]:
        result = await self.session.execute(
            select(Appointment)
            .where(Appointment.patient_id == patient_id)
            .order_by(Appointment.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())

    async def reserve_slot(self, doctor_name: str, scheduled_at: str) -> SlotReservation | None:
        existing = await self.session.execute(
            select(SlotReservation).where(
                SlotReservation.doctor_name == doctor_name,
                SlotReservation.scheduled_at == scheduled_at,
                SlotReservation.is_active == True,
            )
        )
        if existing.scalar_one_or_none():
            return None  # Slot already reserved
        reservation = SlotReservation(doctor_name=doctor_name, scheduled_at=scheduled_at)
        self.session.add(reservation)
        await self.session.commit()
        await self.session.refresh(reservation)
        return reservation

    async def unreserve_slot(self, reservation_id: str) -> bool:
        result = await self.session.execute(
            select(SlotReservation).where(SlotReservation.id == reservation_id)
        )
        reservation = result.scalar_one_or_none()
        if not reservation:
            return False
        reservation.is_active = False
        await self.session.commit()
        return True

    async def confirm(self, appointment_id: str) -> Appointment | None:
        appt = await self.get_by_id(appointment_id)
        if not appt:
            return None
        appt.status = "confirmed"
        await self.session.commit()
        await self.session.refresh(appt)
        return appt

    async def cancel(self, appointment_id: str) -> bool:
        appt = await self.get_by_id(appointment_id)
        if not appt:
            return False
        appt.status = "cancelled"
        await self.session.commit()
        return True
