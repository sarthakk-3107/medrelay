import uuid
from fastapi import APIRouter
from pydantic import BaseModel
from gateway.app.auth.jwt_handler import create_access_token

router = APIRouter(prefix="/auth", tags=["auth"])


class LoginRequest(BaseModel):
    email: str
    password: str


@router.post("/login")
async def login(req: LoginRequest):
    """Demo login — accepts any credentials and returns a JWT.
    In production, validate against a user store."""
    user_id = uuid.uuid4().hex[:12]
    token = create_access_token(user_id=user_id, email=req.email)
    return {
        "access_token": token,
        "token_type": "bearer",
        "user_id": user_id,
    }
