import os
from datetime import datetime, timedelta
from langchain_core.tools import tool
from pymongo import MongoClient
from bson import ObjectId
from dotenv import load_dotenv

load_dotenv()

_client = MongoClient(os.getenv("MONGODB_URL"))
_db = _client[os.getenv("DATABASE_NAME", "solo_leveling")]

@tool
def get_user_stats(user_id:str) -> str:
    """
    Get a hunter's current stats: level, total XP, rank, and streak days.
    ALWAYS call this first before generating any quest. You must understand
    the hunter's current strength and rank before assigning any challenge.
    Returns a text summary of the hunter's current status.
    """

    try:
        user = _db["users"].find_one({"_id": ObjectId(user_id)})
        if not user:
            return "Hunter not found."
        return (
            f"Hunter: {user['username']}\n"
            f"Level: {user.get('level', 1)}\n"
            f"Total XP: {user.get('total_xp', 0)}\n"
            f"Rank: {user.get('rank', 'E-rank Hunter')}\n"
            f"Streak: {user.get('streak_days', 0)} days\n"
        )
    except Exception as e:
        return f"Error fetching stats: {str(e)}"
    
@tool
def get_recent_quests(user_id: str) -> str:
    """
    Get the hunter's quest history from the last 7 days.
    Use this to understand what the hunter has been doing,
    what they're succeeding at, and what they're struggling with.
    Returns completion rates by category so you can identify
    weak areas that need more focus.
    """

    try:
        week_ago = datetime.utcnow() - timedelta(days=7)

        quests = list(_db["quests"].find({
            "user_id": user_id,
            "created_at": {"$gte": week_ago}
        }))

        if not quests:
            return "No quests found in the last 7 days. This hunter is just starting out."
        
        total = len(quests)
        completed = sum(1 for q in quests if q.get("is_completed"))
        completion_rate = round((completed / total) * 100)

        by_category = {}
        for q in quests:
            cat = q.get("category", "unknown")
            if cat not in by_category:
                by_category[cat] = {"total": 0, "completed": 0}
            by_category[cat]["total"] += 1
            if q.get("is_completed"):
                by_category[cat]["completed"] += 1

        category_summary = ""
        for cat, counts in by_category.items():
            rate = round((counts["completed"] / counts["total"]) * 100)
            category_summary += f"  - {cat}: {counts['completed']}/{counts['total']} completed ({rate}%)\n"

        return (
            f"Last 7 days: {total} quests, {completed} completed ({completion_rate}% rate)\n"
            f"By category:\n{category_summary}"
        )
    except Exception as e:
        return f"Error fetching quest history: {str(e)}"
    
@tool
def get_weak_areas(user_id: str) -> str:
    """
    Identify the hunter's weakest skill areas — categories where they
    have the lowest XP or lowest completion rates. Use this when you
    want to assign a growth-focused quest that targets their gaps.
    Call this if you want to push the hunter to improve a weak area.
    """
    try:
        # All completed quests to find XP distribution
        completed_quests = list(_db["quests"].find({
            "user_id": user_id,
            "is_completed": True
        }))

        if not completed_quests:
            return "No completed quests yet. Hunter is brand new — start with E-rank basics."
        
        xp_by_category = {}
        for q in completed_quests:
            cat = q.get("category", "unknown")
            xp = q.get("xp_reward", 0)
            xp_by_category[cat] = xp_by_category.get(cat, 0) + xp

        # Sort to find weakest
        sorted_cats = sorted(xp_by_category.items(), key=lambda x: x[1])

        xp_by_category = {}
        for q in completed_quests:
            cat = q.get("category", "unknown")
            xp = q.get("xp_reward", 0)
            xp_by_category[cat] = xp_by_category.get(cat, 0) + xp

        # Sort to find weakest
        sorted_cats = sorted(xp_by_category.items(), key=lambda x: x[1])

        all_categories = ["fitness","learning","discipline","social","creativity","mindfulness"]
        untouched = [c for c in all_categories if c not in xp_by_category]

        result = "XP by category (lowest first = weakest):\n"
        for cat, xp in sorted_cats:
            result += f"  - {cat}: {xp} XP\n"

        if untouched:
            result += f"Never attempted: {', '.join(untouched)}\n"

        return result
    except Exception as e:
        return f"Error fetching weak areas: {str(e)}"
    

@tool
def save_quest_to_db(
    user_id: str,
    title: str,
    description: str,
    difficulty: str,
    category: str,
    xp_reward: int,
    reason: str
) -> str:
    """
    Save a generated quest to the database. Call this ONLY after you have
    decided on the final quest details. Do not call this multiple times.
    Difficulty must be one of: E, D, C, B, A, S.
    Category must be one of: fitness, learning, discipline, social, creativity, mindfulness.
    xp_reward should match difficulty: E=50, D=100, C=200, B=400, A=700, S=1200.
    reason is a short explanation of why you chose this quest for this hunter.
    """

    try:
        valid_difficulties = ["E", "D", "C", "B", "A", "S"]
        valid_categories = ["fitness", "learning", "discipline", "social", "creativity", "mindfulness"]

        if difficulty not in valid_difficulties:
            return f"Invalid difficulty '{difficulty}'. Must be one of: {valid_difficulties}"
        if category not in valid_categories:
            return f"Invalid category '{category}'. Must be one of: {valid_categories}"
        
        now = datetime.utcnow()
        quest_doc = {
            "user_id": user_id,
            "title": title,
            "description": description,
            "difficulty": difficulty,
            "category": category,
            "xp_reward": xp_reward,
            "is_completed": False,
            "is_ai_generated": True,   # marks this as AI-created
            "ai_reason": reason,        # stores the agent's reasoning
            "created_at": now,
            "expires_at": now + timedelta(hours=24),
            "completed_at": None,
        }

        result = _db["quests"].insert_one(quest_doc)
        quest_id = str(result.inserted_id)

        return f"Quest saved successfully. Quest ID: {quest_id}"
    except Exception as e:
        return f"Error saving quest: {str(e)}"
    
QUEST_AGENT_TOOLS = [
    get_user_stats,
    get_recent_quests,
    get_weak_areas,
    save_quest_to_db,
]