import asyncio
from grpc import aio
from shared.database import init_db
from shared.tracing import setup_logging
from services.billing.app.grpc_server import BillingServiceServicer
from proto import billing_pb2_grpc

logger = setup_logging("billing")


async def serve():
    await init_db()
    server = aio.server()
    billing_pb2_grpc.add_BillingServiceServicer_to_server(
        BillingServiceServicer(), server
    )
    server.add_insecure_port("[::]:50054")
    logger.info("Billing Service started on port 50054")
    await server.start()
    await server.wait_for_termination()


if __name__ == "__main__":
    asyncio.run(serve())
