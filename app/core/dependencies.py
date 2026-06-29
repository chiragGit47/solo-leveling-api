from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from bson import ObjectId
from app.core.security import decode_access_token
from app.db.mongo import users_collection

bearer_scheme = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme)
) -> dict:
    """
    This function runs BEFORE any protected endpoint.
    It reads the Authorization header, decodes the JWT,
    fetches the user from MongoDB, and returns the user dict.

    If anything goes wrong (missing token, expired, tampered),
    it raises 401 and the endpoint never runs.

    Usage in any endpoint:
        async def my_endpoint(current_user = Depends(get_current_user)):
            # current_user is the full user document from MongoDB
    """

    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired token. Please log in again.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    token = credentials.credentials
    payload = decode_access_token(token)

    if payload is None:
        raise credentials_error
    
    user_id: str = payload.get("sub")
    if not user_id:
        raise credentials_error
    
    try:
        user = await users_collection.find_one({"_id": ObjectId(user_id)})
    except Exception:
        raise credentials_error

    if not user:
        raise credentials_error

    user["id"] = str(user["_id"])
    return user