from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from gateway.app.grpc_clients.clients import clients
from proto import billing_pb2

router = APIRouter(prefix="/billing", tags=["billing"])


class VerifyEligibilityRequest(BaseModel):
    patient_id: str
    insurance_id: str


class CreateClaimRequest(BaseModel):
    patient_id: str
    appointment_id: str
    preauth_id: str
    amount: float


@router.post("/verify-eligibility")
async def verify_eligibility(req: VerifyEligibilityRequest):
    try:
        resp = await clients.billing.VerifyEligibility(
            billing_pb2.VerifyEligibilityRequest(
                patient_id=req.patient_id,
                insurance_id=req.insurance_id,
            )
        )
        return {
            "eligible": resp.eligible,
            "insurance_id": resp.insurance_id,
            "plan_name": resp.plan_name,
            "hold_id": resp.hold_id,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/claims", status_code=201)
async def create_claim(req: CreateClaimRequest):
    try:
        resp = await clients.billing.CreateClaim(
            billing_pb2.CreateClaimRequest(
                patient_id=req.patient_id,
                appointment_id=req.appointment_id,
                preauth_id=req.preauth_id,
                amount=req.amount,
            )
        )
        return {
            "claim_id": resp.claim_id,
            "status": resp.status,
            "amount": resp.amount,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
