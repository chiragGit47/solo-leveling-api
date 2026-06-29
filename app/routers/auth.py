from fastapi import APIRouter, HTTPException, status
from datetime import datetime
from app.models.user import UserCreate, UserLogin, UserResponse
from app.core.security import hash_password, verify_password, create_access_token
from app.db.mongo import users_collection

router = APIRouter(prefix="/auth", tags=["🔐 Auth"])

@router.post("/register", status_code=201)
async def register(user_data : UserCreate):

    """
    Register a new hunter.

    Steps:
    1. Check the email isn't already taken
    2. Hash the password (never store plain text)
    3. Save the user document to MongoDB
    4. Return a JWT token so they're logged in immediately
    """

    existing = await users_collection.find_one({"email": user_data.email})

    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An account with this email already exists."
        )
    
    existing_username = await users_collection.find_one(
        {"username": user_data.username}
    )
    if existing_username:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This hunter name is already taken."
        )
    
    hashed = hash_password(user_data.password)

    user_doc = {
        "username": user_data.username,
        "email": user_data.email,
        "hashed_password": hashed,   # ← never the plain password
        "level": 1,
        "total_xp": 0,
        "streak_days": 0,
        "rank": "E-rank Hunter",
        "created_at": datetime.utcnow(),
    }

    result = await users_collection.insert_one(user_doc)
    user_id = str(result.inserted_id)

    token = create_access_token(data={
        "sub": user_id,          # "sub" = subject (standard JWT field)
        "email": user_data.email,
        "username": user_data.username,
    })

    return {
        "access_token": token,
        "token_type": "bearer",
        "message": f"Welcome, {user_data.username}. Your journey as a Hunter begins.",
        "user": {
            "id": user_id,
            "username": user_data.username,
            "email": user_data.email,
            "level": 1,
            "total_xp": 0,
            "rank": "E-rank Hunter",
        }
    }

@router.post("/login")
async def login(credentials: UserLogin):
    """
    Login an existing hunter.

    Important: we give the same vague error whether the email
    doesn't exist OR the password is wrong. This prevents
    attackers from probing which emails are registered.
    """
    # Find user by email
    user = await users_collection.find_one({"email": credentials.email})

    # Same error message whether email missing or password wrong
    # Never tell an attacker which one failed
    invalid_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid credentials.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if not user:
        raise invalid_error

    if not verify_password(credentials.password, user["hashed_password"]):
        raise invalid_error
    
    # Credentials valid — issue a fresh token
    user_id = str(user["_id"])
    token = create_access_token(data={
        "sub": user_id,
        "email": user["email"],
        "username": user["username"],
    })

    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user_id,
            "username": user["username"],
            "email": user["email"],
            "level": user["level"],
            "total_xp": user["total_xp"],
            "rank": user.get("rank", "E-rank Hunter"),
        }
    }