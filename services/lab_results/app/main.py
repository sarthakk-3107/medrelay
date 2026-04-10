import asyncio
from grpc import aio
from shared.database import init_db
from shared.tracing import setup_logging
from services.lab_results.app.grpc_server import LabResultServiceServicer
from proto import lab_result_pb2_grpc

logger = setup_logging("lab_results")


async def serve():
    await init_db()
    server = aio.server()
    lab_result_pb2_grpc.add_LabResultServiceServicer_to_server(
        LabResultServiceServicer(), server
    )
    server.add_insecure_port("[::]:50053")
    logger.info("Lab Results Service started on port 50053")
    await server.start()
    await server.wait_for_termination()


if __name__ == "__main__":
    asyncio.run(serve())
