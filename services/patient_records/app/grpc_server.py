import grpc
from grpc import aio
import logging
from shared.database import async_session
from services.patient_records.app.repository import PatientRepository
from proto import patient_pb2, patient_pb2_grpc

logger = logging.getLogger("patient_records")


class PatientServiceServicer(patient_pb2_grpc.PatientServiceServicer):

    async def GetPatient(self, request, context):
        async with async_session() as session:
            repo = PatientRepository(session)
            patient = await repo.get_by_id(request.patient_id)
            if not patient:
                context.set_code(grpc.StatusCode.NOT_FOUND)
                context.set_details(f"Patient {request.patient_id} not found")
                return patient_pb2.PatientResponse()
            return self._to_response(patient)

    async def CreatePatient(self, request, context):
        async with async_session() as session:
            repo = PatientRepository(session)
            patient = await repo.create(
                first_name=request.first_name,
                last_name=request.last_name,
                date_of_birth=request.date_of_birth,
                email=request.email,
                phone=request.phone,
                insurance_id=request.insurance_id,
            )
            logger.info(f"Created patient: {patient.id}")
            return self._to_response(patient)

    async def UpdatePatient(self, request, context):
        async with async_session() as session:
            repo = PatientRepository(session)
            patient = await repo.update(
                request.patient_id,
                first_name=request.first_name,
                last_name=request.last_name,
                email=request.email,
                phone=request.phone,
            )
            if not patient:
                context.set_code(grpc.StatusCode.NOT_FOUND)
                context.set_details(f"Patient {request.patient_id} not found")
                return patient_pb2.PatientResponse()
            return self._to_response(patient)

    async def SearchPatients(self, request, context):
        async with async_session() as session:
            repo = PatientRepository(session)
            patients = await repo.search(request.query, request.limit or 10)
            return patient_pb2.SearchPatientsResponse(
                patients=[self._to_response(p) for p in patients]
            )

    async def VerifyExists(self, request, context):
        async with async_session() as session:
            repo = PatientRepository(session)
            exists = await repo.exists(request.patient_id)
            return patient_pb2.VerifyExistsResponse(
                exists=exists, patient_id=request.patient_id
            )

    @staticmethod
    def _to_response(patient):
        return patient_pb2.PatientResponse(
            patient_id=patient.id,
            first_name=patient.first_name,
            last_name=patient.last_name,
            date_of_birth=patient.date_of_birth,
            email=patient.email,
            phone=patient.phone,
            insurance_id=patient.insurance_id,
            created_at=patient.created_at.isoformat(),
        )
