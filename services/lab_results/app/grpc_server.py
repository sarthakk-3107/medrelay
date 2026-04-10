import grpc
import logging
from shared.database import async_session
from shared.events import event_bus, Event
from services.lab_results.app.repository import LabResultRepository
from proto import lab_result_pb2, lab_result_pb2_grpc

logger = logging.getLogger("lab_results")


class LabResultServiceServicer(lab_result_pb2_grpc.LabResultServiceServicer):

    async def CreateLabResult(self, request, context):
        async with async_session() as session:
            repo = LabResultRepository(session)
            result = await repo.create(
                patient_id=request.patient_id,
                test_name=request.test_name,
                result_value=request.result_value,
                unit=request.unit,
                reference_range=request.reference_range,
                status=request.status or "completed",
                ordered_by=request.ordered_by,
            )
            logger.info(f"Created lab result: {result.id}")
            # Publish event for downstream consumers
            await event_bus.publish(Event(
                event_type="lab_result.created",
                payload={"result_id": result.id, "patient_id": result.patient_id, "test_name": result.test_name},
                source="lab_results",
            ))
            return self._to_response(result)

    async def GetLabResult(self, request, context):
        async with async_session() as session:
            repo = LabResultRepository(session)
            result = await repo.get_by_id(request.result_id)
            if not result:
                context.set_code(grpc.StatusCode.NOT_FOUND)
                context.set_details("Lab result not found")
                return lab_result_pb2.LabResultResponse()
            return self._to_response(result)

    async def ListLabResults(self, request, context):
        async with async_session() as session:
            repo = LabResultRepository(session)
            results = await repo.list_by_patient(request.patient_id, request.limit or 20)
            return lab_result_pb2.ListLabResultsResponse(
                results=[self._to_response(r) for r in results]
            )

    @staticmethod
    def _to_response(result):
        return lab_result_pb2.LabResultResponse(
            result_id=result.id,
            patient_id=result.patient_id,
            test_name=result.test_name,
            result_value=result.result_value,
            unit=result.unit,
            reference_range=result.reference_range,
            status=result.status,
            ordered_by=result.ordered_by,
            created_at=result.created_at.isoformat(),
        )
