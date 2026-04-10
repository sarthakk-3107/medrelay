import grpc
import logging
from shared.database import async_session
from services.billing.app.repository import BillingRepository
from proto import billing_pb2, billing_pb2_grpc

logger = logging.getLogger("billing")


class BillingServiceServicer(billing_pb2_grpc.BillingServiceServicer):

    async def VerifyEligibility(self, request, context):
        async with async_session() as session:
            repo = BillingRepository(session)
            # Simulate insurance verification — always eligible for demo
            hold = await repo.create_hold(request.patient_id, request.insurance_id)
            logger.info(f"Insurance verified for patient {request.patient_id}, hold: {hold.id}")
            return billing_pb2.EligibilityResponse(
                eligible=True,
                insurance_id=request.insurance_id,
                plan_name="Premium Health Plan",
                hold_id=hold.id,
            )

    async def CreatePreauth(self, request, context):
        async with async_session() as session:
            repo = BillingRepository(session)
            preauth = await repo.create_preauth(
                request.patient_id, request.appointment_id, request.insurance_id
            )
            logger.info(f"Preauth created: {preauth.id}")
            return billing_pb2.PreauthResponse(
                preauth_id=preauth.id, approved=True, reason="Auto-approved"
            )

    async def CancelPreauth(self, request, context):
        async with async_session() as session:
            repo = BillingRepository(session)
            success = await repo.cancel_preauth(request.preauth_id)
            return billing_pb2.BillingStatusResponse(
                success=success, message="Cancelled" if success else "Not found"
            )

    async def ReleaseHold(self, request, context):
        async with async_session() as session:
            repo = BillingRepository(session)
            success = await repo.release_hold(request.hold_id)
            return billing_pb2.BillingStatusResponse(
                success=success, message="Released" if success else "Not found"
            )

    async def CreateClaim(self, request, context):
        async with async_session() as session:
            repo = BillingRepository(session)
            claim = await repo.create_claim(
                request.patient_id, request.appointment_id, request.preauth_id, request.amount
            )
            logger.info(f"Claim created: {claim.id}")
            return billing_pb2.ClaimResponse(
                claim_id=claim.id, status=claim.status, amount=claim.amount
            )
