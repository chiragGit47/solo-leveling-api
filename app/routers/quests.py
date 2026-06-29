from fastapi import APIRouter, HTTPException, Path, Query, Depends
from typing import List,Optional
from datetime import datetime, timedelta
import uuid
from bson import ObjectId
from app.models.quest import (
    QuestCreate,
    QuestComplete,
    QuestResponse,
    QuestDifficulty,
    QuestCategory
)
from app.services.xp_engine import calculate_quest_xp
from app.db.mongo import quests_collection
from app.core.dependencies import get_current_user

router = APIRouter(prefix="/quests",tags=["quests"])



def quest_from_db(doc: dict) -> dict:
    doc["id"] = str(doc["_id"])
    return doc




    

# used for creating a quest
@router.post("/", response_model=QuestResponse, status_code=201)
async def create_quest(quest_data:QuestCreate,current_user: dict = Depends(get_current_user)):
    """
    Create a new quest manually.

    The hunter defines their own challenge.
    AI-generated quests come from a different endpoint.
    """

    now = datetime.utcnow()

    quest_doc = {
        "user_id": current_user["id"],   # hardcoded for now, auth lesson replaces this
        "title": quest_data.title,
        "description": quest_data.description,
        "difficulty": quest_data.difficulty.value,
        "category": quest_data.category.value,
        "xp_reward": quest_data.xp_reward,
        "is_completed": False,
        "is_ai_generated": False,
        "created_at": now,
        "expires_at": now + timedelta(hours=quest_data.due_hours or 24),
        "completed_at": None,
    }

    result = await quests_collection.insert_one(quest_doc)
    created = await quests_collection.find_one({"_id": result.inserted_id})

    return quest_from_db(created)
    

# used for geting the list of request back
@router.get("/", response_model=List[QuestResponse])
async def list_quests(
    completed: Optional[bool] = Query(
        default=None,
        description="Filter by completion status. Omit to get all.",
        
    ),
    category: Optional[QuestCategory] = Query(
        default=None,
        description="Filter by category"
    ),
    current_user: dict = Depends(get_current_user)
):
    """
    Get all quests for the current hunter.

    Supports filtering by completion status and category.
    Example: GET /quests/?completed=false&category=fitness
    """

    filters = {"user_id": current_user["id"]} 


    if completed is not None:
        filters["is_completed"] = completed

    if category is not None:
        filters["category"] = category.value

    cursor = quests_collection.find(filters)
    quests = await cursor.to_list(length=100)

    return [quest_from_db(q) for q in quests]

@router.get("/{quest_id}", response_model=QuestResponse)
async def get_quest(quest_id: str = Path(description="Quest ID")):
    # ObjectId() converts the string ID back to MongoDB's format
    try:
        oid = ObjectId(quest_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid quest ID format.")

    quest = await quests_collection.find_one({"_id": oid})

    if not quest:
        raise HTTPException(status_code=404, detail="Quest not found, Hunter.")

    return quest_from_db(quest)

#completing a quest

@router.post("/{quest_id}/complete")
async def complete_quest(
    quest_id: str,
    completion_data: Optional[QuestComplete] = None,
    current_user: dict = Depends(get_current_user)
):
    try:
        oid = ObjectId(quest_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid quest ID format.")

    quest = await quests_collection.find_one({"_id": oid})
    if quest["user_id"] != current_user["id"]:
        raise HTTPException(
            status_code=403,
            detail="This is not your quest, Hunter."
        )

    if not quest:
        raise HTTPException(status_code=404, detail="Quest not found.")

    if quest["is_completed"]:
        raise HTTPException(
            status_code=400,
            detail="Quest already completed. No double XP, Hunter."
        )

    # update_one() modifies a single document
    # $set operator updates only the specified fields
    update_data = {
        "is_completed": True,
        "completed_at": datetime.utcnow(),
    }

    if completion_data and completion_data.completion_note:
        update_data["completion_note"] = completion_data.completion_note

    await quests_collection.update_one(
        {"_id": oid},
        {"$set": update_data}
    )

    xp_earned = calculate_quest_xp(
        base_xp=quest["xp_reward"],
        streak_days=0
    )

    return {
        "message": "Quest complete! Well done, Hunter.",
        "quest_title": quest["title"],
        "xp_earned": xp_earned,
        "quest_id": quest_id,
    }

# delete quest
@router.delete("/{quest_id}", status_code=204)
async def delete_quest(quest_id: str):
    try:
        oid = ObjectId(quest_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid quest ID format.")

    result = await quests_collection.delete_one({"_id": oid})

    # deleted_count tells us if anything was actually removed
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Quest not found.")
