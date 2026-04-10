import asyncio
import logging
from grpc import aio
from shared.database import init_db
from shared.tracing import setup_logging
from services.patient_records.app.grpc_server import PatientServiceServicer
from proto import patient_pb2_grpc

logger = setup_logging("patient_records")


async def serve():
    await init_db()
    server = aio.server()
    patient_pb2_grpc.add_PatientServiceServicer_to_server(
        PatientServiceServicer(), server
    )
    server.add_insecure_port("[::]:50051")
    logger.info("Patient Records Service started on port 50051")
    await server.start()
    await server.wait_for_termination()


if __name__ == "__main__":
    asyncio.run(serve())
