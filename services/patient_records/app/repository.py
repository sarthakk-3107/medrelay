from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from services.patient_records.app.models import Patient


class PatientRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, **kwargs) -> Patient:
        patient = Patient(**kwargs)
        self.session.add(patient)
        await self.session.commit()
        await self.session.refresh(patient)
        return patient

    async def get_by_id(self, patient_id: str) -> Patient | None:
        result = await self.session.execute(
            select(Patient).where(Patient.id == patient_id)
        )
        return result.scalar_one_or_none()

    async def update(self, patient_id: str, **kwargs) -> Patient | None:
        patient = await self.get_by_id(patient_id)
        if not patient:
            return None
        for key, value in kwargs.items():
            if value and hasattr(patient, key):
                setattr(patient, key, value)
        await self.session.commit()
        await self.session.refresh(patient)
        return patient

    async def search(self, query: str, limit: int = 10) -> list[Patient]:
        result = await self.session.execute(
            select(Patient)
            .where(
                (Patient.first_name.ilike(f"%{query}%"))
                | (Patient.last_name.ilike(f"%{query}%"))
                | (Patient.email.ilike(f"%{query}%"))
            )
            .limit(limit)
        )
        return list(result.scalars().all())

    async def exists(self, patient_id: str) -> bool:
        patient = await self.get_by_id(patient_id)
        return patient is not None
