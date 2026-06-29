from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv
import os

load_dotenv() 

MONGODB_URL = os.getenv("MONGODB_URL")
DATABASE_NAME = os.getenv("DATABASE_NAME", "solo-leveling")

client = AsyncIOMotorClient(MONGODB_URL)
db = client[DATABASE_NAME]

users_collection = db["users"]
quests_collection = db["quests"]
habits_collection = db["habits"]

async def connect_db():
    """called when API first starts up."""

    try:
        await client.admin.command('ping')
        print("✅ Connected to MongoDB Atlas")

    except Exception as e:
        print(f"❌ Failed to connect to MongoDB: {e}")
        raise e
    

async def close_db():
    """Called when FastAPI shuts down."""
    client.close()
    print("MongoDB connection closed")