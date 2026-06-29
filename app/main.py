from fastapi import FastAPI, HTTPException
from contextlib import asynccontextmanager
from app.models.user import UserCreate, UserResponse
from app.services.xp_engine import calculate_level, xp_to_next_level, get_rank_name
from app.routers import quests
from app.db.mongo import connect_db, close_db
from app.routers import quests, auth    
from app.routers import quests, auth, ai 

asynccontextmanager
async def lifespan(app: FastAPI):
    await connect_db()   # startup
    yield                # server runs here
    await close_db()

app = FastAPI(
    title="Solo Leveling API",
    description="The backend brain of your growth system",
    version="0.1.0",
    lifespan=lifespan
)

app.include_router(auth.router) 
app.include_router(quests.router)
app.include_router(ai.router)




@app.get("/health")
async def health_check():
    return {
        "status": "ok",
            "message": "The system is online , Hunter ."
            }

@app.post("/users/register", response_model = dict)
async def register_user(user: UserCreate):
    """
    Register a new user 
    - username must be 3-30 characters
    - email must be valid format
    - password must be at least 8 characters

    FastAPI reads the type hint 'user_data: UserCreate' and
    automatically validates the request body against that model.
    If validation fails, it returns a 422 error before this
    function body runs at all.
    """

    return {
        "message": f"Welcome,Hunter {user.username}. Your journey begins.",
        "username": user.username,
        "email": user.email
    }