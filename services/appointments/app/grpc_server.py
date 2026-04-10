import grpc
import logging
from shared.database import async_session
from services.appointments.app.repository import AppointmentRepository
from proto import appointment_pb2, appointment_pb2_grpc

logger = logging.getLogger("appointments")


class AppointmentServiceServicer(appointment_pb2_grpc.AppointmentServiceServicer):

    async def CreateAppointment(self, request, context):
        async with async_session() as session:
            repo = AppointmentRepository(session)
            appt = await repo.create(
                patient_id=request.patient_id,
                doctor_name=request.doctor_name,
                department=request.department,
                scheduled_at=request.scheduled_at,
                reason=request.reason,
            )
            logger.info(f"Created appointment: {appt.id}")
            return self._to_response(appt)

    async def GetAppointment(self, request, context):
        async with async_session() as session:
            repo = AppointmentRepository(session)
            appt = await repo.get_by_id(request.appointment_id)
            if not appt:
                context.set_code(grpc.StatusCode.NOT_FOUND)
                context.set_details("Appointment not found")
                return appointment_pb2.AppointmentResponse()
            return self._to_response(appt)

    async def ListAppointments(self, request, context):
        async with async_session() as session:
            repo = AppointmentRepository(session)
            appts = await repo.list_by_patient(request.patient_id, request.limit or 20)
            return appointment_pb2.ListAppointmentsResponse(
                appointments=[self._to_response(a) for a in appts]
            )

    async def ReserveSlot(self, request, context):
        async with async_session() as session:
            repo = AppointmentRepository(session)
            reservation = await repo.reserve_slot(request.doctor_name, request.scheduled_at)
            if not reservation:
                return appointment_pb2.ReserveSlotResponse(reserved=False, reservation_id="")
            return appointment_pb2.ReserveSlotResponse(
                reserved=True, reservation_id=reservation.id
            )

    async def UnreserveSlot(self, request, context):
        async with async_session() as session:
            repo = AppointmentRepository(session)
            success = await repo.unreserve_slot(request.reservation_id)
            return appointment_pb2.StatusResponse(success=success, message="Slot unreserved" if success else "Not found")

    async def ConfirmAppointment(self, request, context):
        async with async_session() as session:
            repo = AppointmentRepository(session)
            appt = await repo.confirm(request.appointment_id)
            if not appt:
                context.set_code(grpc.StatusCode.NOT_FOUND)
                return appointment_pb2.AppointmentResponse()
            return self._to_response(appt)

    async def CancelAppointment(self, request, context):
        async with async_session() as session:
            repo = AppointmentRepository(session)
            success = await repo.cancel(request.appointment_id)
            return appointment_pb2.StatusResponse(success=success, message="Cancelled" if success else "Not found")

    @staticmethod
    def _to_response(appt):
        return appointment_pb2.AppointmentResponse(
            appointment_id=appt.id,
            patient_id=appt.patient_id,
            doctor_name=appt.doctor_name,
            department=appt.department,
            scheduled_at=appt.scheduled_at,
            reason=appt.reason,
            status=appt.status,
            created_at=appt.created_at.isoformat(),
        )
