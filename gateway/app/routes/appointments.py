import uuid
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from gateway.app.grpc_clients.clients import clients, PATIENT_HOST, APPOINTMENT_HOST, BILLING_HOST
from proto import appointment_pb2
from saga.workflows.schedule_appointment import ScheduleAppointmentSaga
from saga.orchestrator import SagaState

router = APIRouter(prefix="/appointments", tags=["appointments"])


class ScheduleAppointmentRequest(BaseModel):
    patient_id: str
    doctor_name: str
    department: str = "General"
    scheduled_at: str
    reason: str = ""
    insurance_id: str = ""


def _appt_dict(resp):
    return {
        "appointment_id": resp.appointment_id,
        "patient_id": resp.patient_id,
        "doctor_name": resp.doctor_name,
        "department": resp.department,
        "scheduled_at": resp.scheduled_at,
        "reason": resp.reason,
        "status": resp.status,
        "created_at": resp.created_at,
    }


@router.post("/schedule", status_code=201)
async def schedule_appointment(req: ScheduleAppointmentRequest):
    """Schedule an appointment using SAGA orchestration across 4 services."""
    saga_id = f"schedule-{uuid.uuid4().hex[:8]}"
    saga_builder = ScheduleAppointmentSaga(
        patient_host=PATIENT_HOST,
        appointment_host=APPOINTMENT_HOST,
        billing_host=BILLING_HOST,
    )
    orchestrator = saga_builder.build(saga_id)

    context = await orchestrator.execute({
        "patient_id": req.patient_id,
        "doctor_name": req.doctor_name,
        "department": req.department,
        "scheduled_at": req.scheduled_at,
        "reason": req.reason,
        "insurance_id": req.insurance_id,
    })

    if context.state == SagaState.FAILED:
        raise HTTPException(
            status_code=400,
            detail={
                "message": "Appointment scheduling failed",
                "saga_id": saga_id,
                "error": context.error,
                "state": context.state.value,
            },
        )

    return {
        "message": "Appointment scheduled successfully",
        "saga_id": saga_id,
        "appointment": context.results.get("confirm_appointment", {}),
        "insurance": context.results.get("check_insurance", {}),
        "preauth": context.results.get("create_preauth", {}),
    }


@router.get("/{appointment_id}")
async def get_appointment(appointment_id: str):
    try:
        resp = await clients.appointment.GetAppointment(
            appointment_pb2.GetAppointmentRequest(appointment_id=appointment_id)
        )
        if not resp.appointment_id:
            raise HTTPException(status_code=404, detail="Appointment not found")
        return _appt_dict(resp)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/patient/{patient_id}")
async def list_patient_appointments(patient_id: str, limit: int = 20):
    try:
        resp = await clients.appointment.ListAppointments(
            appointment_pb2.ListAppointmentsRequest(patient_id=patient_id, limit=limit)
        )
        return [_appt_dict(a) for a in resp.appointments]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{appointment_id}")
async def cancel_appointment(appointment_id: str):
    try:
        resp = await clients.appointment.CancelAppointment(
            appointment_pb2.CancelAppointmentRequest(appointment_id=appointment_id)
        )
        return {"success": resp.success, "message": resp.message}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
