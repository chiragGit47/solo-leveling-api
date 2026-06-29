from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
from dotenv import load_dotenv
import hashlib
import base64
import bcrypt
import os

load_dotenv()

JWT_SECRET = os.getenv("JWT_SECRET")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 10080))


def _prepare_password(password: str) -> bytes:
    """
    SHA-256 the password first, then base64 encode it.
    This collapses any length password into a fixed 44-char string
    — always under bcrypt's 72-byte limit, no entropy lost.
    Returns bytes because bcrypt works on bytes, not strings.
    """
    hashed_bytes = hashlib.sha256(password.encode("utf-8")).digest()
    return base64.b64encode(hashed_bytes)


def hash_password(plain_password: str) -> str:
    """Hash a password for storage. Returns a string for MongoDB."""
    prepared = _prepare_password(plain_password)
    return bcrypt.hashpw(prepared, bcrypt.gensalt()).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Check a plain password against the stored hash."""
    prepared = _prepare_password(plain_password)
    return bcrypt.checkpw(prepared, hashed_password.encode("utf-8"))


# ── JWT (unchanged) ──────────────────────────────────────────
def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + (
        expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, JWT_SECRET, algorithm=JWT_ALGORITHM)


def decode_access_token(token: str) -> Optional[dict]:
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return payload
    except JWTError:
        return None