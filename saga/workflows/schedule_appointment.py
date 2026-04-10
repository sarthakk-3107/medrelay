import grpc
from grpc import aio
import logging
from saga.orchestrator import SagaOrchestrator, SagaStep
from proto import patient_pb2, patient_pb2_grpc
from proto import appointment_pb2, appointment_pb2_grpc
from proto import billing_pb2, billing_pb2_grpc

logger = logging.getLogger("saga.schedule_appointment")


class ScheduleAppointmentSaga:
    """
    SAGA workflow: Schedule an appointment across 4 services.

    Steps:
      1. Verify patient exists (Patient Service) — no compensation
      2. Check insurance eligibility (Billing Service) → compensate: release hold
      3. Reserve time slot (Appointment Service) → compensate: unreserve slot
      4. Create billing pre-auth (Billing Service) → compensate: cancel pre-auth
      5. Confirm appointment (Appointment Service) → compensate: cancel appointment
    """

    def __init__(self, patient_host: str = "localhost:50051",
                 appointment_host: str = "localhost:50052",
                 billing_host: str = "localhost:50054"):
        self.patient_host = patient_host
        self.appointment_host = appointment_host
        self.billing_host = billing_host

    async def _get_channels(self):
        return {
            "patient": aio.insecure_channel(self.patient_host),
            "appointment": aio.insecure_channel(self.appointment_host),
            "billing": aio.insecure_channel(self.billing_host),
        }

    def build(self, saga_id: str) -> SagaOrchestrator:
        steps = [
            SagaStep(
                name="verify_patient",
                action=self._verify_patient,
                compensate=None,  # Read-only
            ),
            SagaStep(
                name="check_insurance",
                action=self._check_insurance,
                compensate=self._release_hold,
            ),
            SagaStep(
                name="reserve_slot",
                action=self._reserve_slot,
                compensate=self._unreserve_slot,
            ),
            SagaStep(
                name="create_preauth",
                action=self._create_preauth,
                compensate=self._cancel_preauth,
            ),
            SagaStep(
                name="confirm_appointment",
                action=self._confirm_appointment,
                compensate=self._cancel_appointment,
            ),
        ]
        return SagaOrchestrator(saga_id, steps)

    # ── Step Actions ──

    async def _verify_patient(self, ctx: dict) -> dict:
        input_data = ctx["input"]
        async with aio.insecure_channel(self.patient_host) as channel:
            stub = patient_pb2_grpc.PatientServiceStub(channel)
            response = await stub.VerifyExists(
                patient_pb2.GetPatientRequest(patient_id=input_data["patient_id"])
            )
            if not response.exists:
                raise Exception(f"Patient {input_data['patient_id']} not found")
            return {"patient_id": response.patient_id, "exists": True}

    async def _check_insurance(self, ctx: dict) -> dict:
        input_data = ctx["input"]
        async with aio.insecure_channel(self.billing_host) as channel:
            stub = billing_pb2_grpc.BillingServiceStub(channel)
            response = await stub.VerifyEligibility(
                billing_pb2.VerifyEligibilityRequest(
                    patient_id=input_data["patient_id"],
                    insurance_id=input_data.get("insurance_id", ""),
                )
            )
            if not response.eligible:
                raise Exception("Insurance not eligible")
            return {"hold_id": response.hold_id, "plan_name": response.plan_name}

    async def _reserve_slot(self, ctx: dict) -> dict:
        input_data = ctx["input"]
        async with aio.insecure_channel(self.appointment_host) as channel:
            stub = appointment_pb2_grpc.AppointmentServiceStub(channel)
            response = await stub.ReserveSlot(
                appointment_pb2.ReserveSlotRequest(
                    doctor_name=input_data["doctor_name"],
                    scheduled_at=input_data["scheduled_at"],
                )
            )
            if not response.reserved:
                raise Exception("Time slot not available")
            return {"reservation_id": response.reservation_id}

    async def _create_preauth(self, ctx: dict) -> dict:
        input_data = ctx["input"]
        async with aio.insecure_channel(self.billing_host) as channel:
            stub = billing_pb2_grpc.BillingServiceStub(channel)
            response = await stub.CreatePreauth(
                billing_pb2.CreatePreauthRequest(
                    patient_id=input_data["patient_id"],
                    appointment_id=input_data.get("appointment_id", "pending"),
                    insurance_id=input_data.get("insurance_id", ""),
                )
            )
            if not response.approved:
                raise Exception(f"Preauth denied: {response.reason}")
            return {"preauth_id": response.preauth_id}

    async def _confirm_appointment(self, ctx: dict) -> dict:
        input_data = ctx["input"]
        reservation_id = ctx["reserve_slot"]["reservation_id"]
        async with aio.insecure_channel(self.appointment_host) as channel:
            stub = appointment_pb2_grpc.AppointmentServiceStub(channel)
            # First create the appointment
            create_resp = await stub.CreateAppointment(
                appointment_pb2.CreateAppointmentRequest(
                    patient_id=input_data["patient_id"],
                    doctor_name=input_data["doctor_name"],
                    department=input_data.get("department", "General"),
                    scheduled_at=input_data["scheduled_at"],
                    reason=input_data.get("reason", ""),
                )
            )
            # Then confirm it
            confirm_resp = await stub.ConfirmAppointment(
                appointment_pb2.ConfirmAppointmentRequest(
                    appointment_id=create_resp.appointment_id,
                    reservation_id=reservation_id,
                )
            )
            return {"appointment_id": confirm_resp.appointment_id, "status": confirm_resp.status}

    # ── Compensating Actions ──

    async def _release_hold(self, ctx: dict) -> None:
        hold_id = ctx.get("check_insurance", {}).get("hold_id")
        if not hold_id:
            return
        async with aio.insecure_channel(self.billing_host) as channel:
            stub = billing_pb2_grpc.BillingServiceStub(channel)
            await stub.ReleaseHold(billing_pb2.ReleaseHoldRequest(hold_id=hold_id))

    async def _unreserve_slot(self, ctx: dict) -> None:
        reservation_id = ctx.get("reserve_slot", {}).get("reservation_id")
        if not reservation_id:
            return
        async with aio.insecure_channel(self.appointment_host) as channel:
            stub = appointment_pb2_grpc.AppointmentServiceStub(channel)
            await stub.UnreserveSlot(
                appointment_pb2.UnreserveSlotRequest(reservation_id=reservation_id)
            )

    async def _cancel_preauth(self, ctx: dict) -> None:
        preauth_id = ctx.get("create_preauth", {}).get("preauth_id")
        if not preauth_id:
            return
        async with aio.insecure_channel(self.billing_host) as channel:
            stub = billing_pb2_grpc.BillingServiceStub(channel)
            await stub.CancelPreauth(
                billing_pb2.CancelPreauthRequest(preauth_id=preauth_id)
            )

    async def _cancel_appointment(self, ctx: dict) -> None:
        appointment_id = ctx.get("confirm_appointment", {}).get("appointment_id")
        if not appointment_id:
            return
        async with aio.insecure_channel(self.appointment_host) as channel:
            stub = appointment_pb2_grpc.AppointmentServiceStub(channel)
            await stub.CancelAppointment(
                appointment_pb2.CancelAppointmentRequest(appointment_id=appointment_id)
            )
