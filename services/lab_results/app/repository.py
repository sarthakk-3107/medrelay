from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from services.lab_results.app.models import LabResult


class LabResultRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, **kwargs) -> LabResult:
        result = LabResult(**kwargs)
        self.session.add(result)
        await self.session.commit()
        await self.session.refresh(result)
        return result

    async def get_by_id(self, result_id: str) -> LabResult | None:
        result = await self.session.execute(
            select(LabResult).where(LabResult.id == result_id)
        )
        return result.scalar_one_or_none()

    async def list_by_patient(self, patient_id: str, limit: int = 20) -> list[LabResult]:
        result = await self.session.execute(
            select(LabResult)
            .where(LabResult.patient_id == patient_id)
            .order_by(LabResult.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())
