import time
import uuid
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from gateway.app.grpc_clients.clients import clients
from gateway.app.auth.jwt_handler import verify_token
from gateway.app.auth.rate_limiter import rate_limiter
from gateway.app.routes import patients, appointments, lab_results, billing, auth, ai
from shared.tracing import setup_logging, trace_id_var, new_trace_id

logger = setup_logging("gateway")

# Public paths that don't require auth
PUBLIC_PATHS = {"/health", "/ready", "/docs", "/openapi.json", "/redoc", "/auth/login"}


@asynccontextmanager
async def lifespan(app: FastAPI):
    await clients.start()
    logger.info("Gateway started — gRPC channels connected")
    yield
    await clients.stop()
    logger.info("Gateway stopped")


app = FastAPI(
    title="MedRelay API Gateway",
    description="Distributed Health Record Exchange — API Gateway",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def tracing_middleware(request: Request, call_next):
    """Add distributed tracing headers to every request."""
    trace_id = request.headers.get("X-Trace-ID", new_trace_id())
    trace_id_var.set(trace_id)
    start_time = time.perf_counter()

    response: Response = await call_next(request)

    elapsed_ms = (time.perf_counter() - start_time) * 1000
    response.headers["X-Trace-ID"] = trace_id
    response.headers["X-Response-Time"] = f"{elapsed_ms:.2f}ms"

    logger.info(
        f"{request.method} {request.url.path} → {response.status_code} ({elapsed_ms:.1f}ms)"
    )
    return response


@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    """Rate limiting — 100 requests per minute per client IP."""
    client_ip = request.client.host if request.client else "unknown"
    allowed, headers = await rate_limiter.is_allowed(client_ip)

    if not allowed:
        return Response(
            content='{"detail":"Rate limit exceeded"}',
            status_code=429,
            media_type="application/json",
            headers=headers,
        )

    response: Response = await call_next(request)
    for k, v in headers.items():
        response.headers[k] = v
    return response


@app.middleware("http")
async def auth_middleware(request: Request, call_next):
    """JWT authentication — skip for public paths."""
    if request.url.path in PUBLIC_PATHS or request.url.path.startswith("/docs"):
        return await call_next(request)

    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        token = auth_header[7:]
        payload = verify_token(token)
        if payload:
            request.state.user_id = payload.user_id
            request.state.email = payload.email
            return await call_next(request)

    # For demo purposes, allow unauthenticated requests
    request.state.user_id = "anonymous"
    request.state.email = ""
    return await call_next(request)


# Health checks
@app.get("/health")
async def health():
    return {"status": "healthy", "service": "gateway"}


@app.get("/ready")
async def ready():
    return {"status": "ready", "service": "gateway"}


# Register routes
app.include_router(auth.router)
app.include_router(patients.router)
app.include_router(appointments.router)
app.include_router(lab_results.router)
app.include_router(billing.router)
app.include_router(ai.router)
