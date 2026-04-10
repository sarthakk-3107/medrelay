import asyncio
from grpc import aio
from shared.tracing import setup_logging
from services.ai_service.app.grpc_server import AIServiceServicer
from proto import ai_service_pb2_grpc

logger = setup_logging("ai_service")


async def serve():
    server = aio.server()
    ai_service_pb2_grpc.add_AIServiceServicer_to_server(
        AIServiceServicer(), server
    )
    server.add_insecure_port("[::]:50055")
    logger.info("AI Service started on port 50055")
    await server.start()
    await server.wait_for_termination()


if __name__ == "__main__":
    asyncio.run(serve())
