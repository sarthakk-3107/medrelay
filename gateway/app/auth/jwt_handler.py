import time
import uuid
import hashlib
import hmac
import json
import base64
from typing import Optional
from dataclasses import dataclass

SECRET_KEY = "medrelay-secret-key-change-in-production"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_SECONDS = 3600  # 1 hour


@dataclass
class TokenPayload:
    user_id: str
    email: str
    exp: float


def _b64encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _b64decode(data: str) -> bytes:
    padding = 4 - len(data) % 4
    if padding != 4:
        data += "=" * padding
    return base64.urlsafe_b64decode(data)


def create_access_token(user_id: str, email: str) -> str:
    header = _b64encode(json.dumps({"alg": ALGORITHM, "typ": "JWT"}).encode())
    payload_data = {
        "user_id": user_id,
        "email": email,
        "exp": time.time() + ACCESS_TOKEN_EXPIRE_SECONDS,
        "jti": uuid.uuid4().hex,
    }
    payload = _b64encode(json.dumps(payload_data).encode())
    signing_input = f"{header}.{payload}"
    signature = _b64encode(
        hmac.new(SECRET_KEY.encode(), signing_input.encode(), hashlib.sha256).digest()
    )
    return f"{header}.{payload}.{signature}"


def verify_token(token: str) -> Optional[TokenPayload]:
    try:
        parts = token.split(".")
        if len(parts) != 3:
            return None
        header, payload, signature = parts
        signing_input = f"{header}.{payload}"
        expected_sig = _b64encode(
            hmac.new(SECRET_KEY.encode(), signing_input.encode(), hashlib.sha256).digest()
        )
        if not hmac.compare_digest(signature, expected_sig):
            return None
        payload_data = json.loads(_b64decode(payload))
        if payload_data["exp"] < time.time():
            return None
        return TokenPayload(
            user_id=payload_data["user_id"],
            email=payload_data["email"],
            exp=payload_data["exp"],
        )
    except Exception:
        return None
