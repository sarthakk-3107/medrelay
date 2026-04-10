from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from services.billing.app.models import InsuranceHold, Preauth, Claim


class BillingRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_hold(self, patient_id: str, insurance_id: str) -> InsuranceHold:
        hold = InsuranceHold(patient_id=patient_id, insurance_id=insurance_id)
        self.session.add(hold)
        await self.session.commit()
        await self.session.refresh(hold)
        return hold

    async def release_hold(self, hold_id: str) -> bool:
        result = await self.session.execute(
            select(InsuranceHold).where(InsuranceHold.id == hold_id)
        )
        hold = result.scalar_one_or_none()
        if not hold:
            return False
        hold.is_active = False
        await self.session.commit()
        return True

    async def create_preauth(self, patient_id: str, appointment_id: str, insurance_id: str) -> Preauth:
        preauth = Preauth(
            patient_id=patient_id,
            appointment_id=appointment_id,
            insurance_id=insurance_id,
        )
        self.session.add(preauth)
        await self.session.commit()
        await self.session.refresh(preauth)
        return preauth

    async def cancel_preauth(self, preauth_id: str) -> bool:
        result = await self.session.execute(
            select(Preauth).where(Preauth.id == preauth_id)
        )
        preauth = result.scalar_one_or_none()
        if not preauth:
            return False
        preauth.is_active = False
        await self.session.commit()
        return True

    async def create_claim(self, patient_id: str, appointment_id: str, preauth_id: str, amount: float) -> Claim:
        claim = Claim(
            patient_id=patient_id,
            appointment_id=appointment_id,
            preauth_id=preauth_id,
            amount=amount,
        )
        self.session.add(claim)
        await self.session.commit()
        await self.session.refresh(claim)
        return claim
