import asyncio
from grpc import aio
from shared.database import init_db
from shared.tracing import setup_logging
from services.appointments.app.grpc_server import AppointmentServiceServicer
from proto import appointment_pb2_grpc

logger = setup_logging("appointments")


async def serve():
    await init_db()
    server = aio.server()
    appointment_pb2_grpc.add_AppointmentServiceServicer_to_server(
        AppointmentServiceServicer(), server
    )
    server.add_insecure_port("[::]:50052")
    logger.info("Appointments Service started on port 50052")
    await server.start()
    await server.wait_for_termination()


if __name__ == "__main__":
    asyncio.run(serve())
