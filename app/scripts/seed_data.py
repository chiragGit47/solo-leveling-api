"""
Solo Leveling API — Seed Data Script
=====================================
Creates two test users with realistic quest history.

User 1: ArjunHunter  → STRUGGLING (38% completion) → triggers adjust_difficulty path
User 2: NoviceHunter → PROGRESSING (80% completion) → triggers generate_briefing path

Run from your project root:
    python scripts/seed_data.py

To wipe and reseed:
    python scripts/seed_data.py --reset
"""

import sys
import os
import argparse
from datetime import datetime, timedelta
from pymongo import MongoClient
from bson import ObjectId
from dotenv import load_dotenv

# ── Path setup ───────────────────────────────────────────────
# Makes sure 'from app.core.security import ...' works
# when running this script from the project root
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

load_dotenv()

# ── Import your security module for consistent password hashing ──
from core.security import hash_password

# ── Connect ─────────────────────────────────────────────────
client = MongoClient(os.getenv("MONGODB_URL"))
db = client[os.getenv("DATABASE_NAME", "solo_leveling")]

# ── Helpers ──────────────────────────────────────────────────
def days_ago(n: int) -> datetime:
    return datetime.utcnow() - timedelta(days=n)

def hours_ago(n: int) -> datetime:
    return datetime.utcnow() - timedelta(hours=n)

def print_header(text: str):
    print(f"\n{'═' * 55}")
    print(f"  {text}")
    print(f"{'═' * 55}")

def print_section(text: str):
    print(f"\n  ── {text}")

def print_ok(text: str):
    print(f"     ✅ {text}")

def print_info(text: str):
    print(f"     ℹ️  {text}")


# ════════════════════════════════════════════════════════════
# USER DEFINITIONS
# ════════════════════════════════════════════════════════════
USERS = [
    {
        "username": "ArjunHunter",
        "email": "arjun@solo.com",
        "password": "Hunter@123",
        "level": 4,
        "total_xp": 3200,
        "rank": "D-rank Hunter",
        "streak_days": 0,        # broken streak → helps trigger struggling
        "created_at": days_ago(45),
        "_note": "STRUGGLING user — low fitness completion, broken streak"
    },
    {
        "username": "NoviceHunter",
        "email": "novice@solo.com",
        "password": "Hunter@123",
        "level": 2,
        "total_xp": 850,
        "rank": "E-rank Hunter",
        "streak_days": 5,
        "created_at": days_ago(14),
        "_note": "PROGRESSING user — solid completion rate"
    },
]


# ════════════════════════════════════════════════════════════
# QUEST DEFINITIONS
# Each quest has a 'user_key' matching the username.
# 'completed' = True/False
# 'days_old' = how many days ago it was created
# ════════════════════════════════════════════════════════════
QUESTS = [

    # ── ArjunHunter: FITNESS (weak area — 2/8 completed = 25%) ──
    {
        "user_key": "ArjunHunter",
        "title": "Run 5km Before Dawn",
        "description": "Complete a 5km run before sunrise. The early hunter catches the XP.",
        "difficulty": "C", "category": "fitness", "xp_reward": 200,
        "completed": True, "days_old": 6,
        "completion_note": "Did it at 5:30am. Brutal but worth it.",
    },
    {
        "user_key": "ArjunHunter",
        "title": "100 Pushups in 30 Minutes",
        "description": "Complete 100 pushups within a 30-minute window. Rest as needed.",
        "difficulty": "B", "category": "fitness", "xp_reward": 400,
        "completed": False, "days_old": 5,
    },
    {
        "user_key": "ArjunHunter",
        "title": "Hold a Plank for 5 Minutes",
        "description": "A single unbroken plank hold. Mental strength is the real challenge.",
        "difficulty": "D", "category": "fitness", "xp_reward": 100,
        "completed": False, "days_old": 5,
    },
    {
        "user_key": "ArjunHunter",
        "title": "Complete a 45-Min HIIT Session",
        "description": "High intensity interval training. No skipping rounds.",
        "difficulty": "B", "category": "fitness", "xp_reward": 400,
        "completed": False, "days_old": 4,
    },
    {
        "user_key": "ArjunHunter",
        "title": "1000 Jump Rope Skips",
        "description": "Complete 1000 consecutive jump rope skips. Reset only if rope catches.",
        "difficulty": "C", "category": "fitness", "xp_reward": 200,
        "completed": True, "days_old": 3,
        "completion_note": "Took 4 attempts. Legs are dead.",
    },
    {
        "user_key": "ArjunHunter",
        "title": "20km Cycling Challenge",
        "description": "Cover 20km on a bicycle. Any terrain counts.",
        "difficulty": "B", "category": "fitness", "xp_reward": 400,
        "completed": False, "days_old": 2,
    },
    {
        "user_key": "ArjunHunter",
        "title": "Morning Yoga — 30 Minutes",
        "description": "Complete a 30-minute yoga session before 8am.",
        "difficulty": "D", "category": "fitness", "xp_reward": 100,
        "completed": False, "days_old": 1,
        "is_ai_generated": True,
        "ai_reason": "Hunter shows physical weakness. Yoga builds foundation before harder fitness quests.",
    },
    {
        "user_key": "ArjunHunter",
        "title": "100 Burpees",
        "description": "Complete 100 burpees. Full extension at top, chest to floor at bottom.",
        "difficulty": "A", "category": "fitness", "xp_reward": 700,
        "completed": False, "days_old": 3,
        "is_ai_generated": True,
        "ai_reason": "Hunter's base fitness data suggests readiness for an A-rank physical challenge.",
    },

    # ── ArjunHunter: LEARNING (strong area — 4/5 = 80%) ──
    {
        "user_key": "ArjunHunter",
        "title": "Complete Python Chapter 7: Async Programming",
        "description": "Work through the async/await chapter. Complete all exercises.",
        "difficulty": "C", "category": "learning", "xp_reward": 200,
        "completed": True, "days_old": 5,
        "completion_note": "Finally understand event loops.",
    },
    {
        "user_key": "ArjunHunter",
        "title": "Read 50 Pages of Clean Code",
        "description": "Read and annotate 50 pages of Clean Code by Robert Martin.",
        "difficulty": "D", "category": "learning", "xp_reward": 100,
        "completed": True, "days_old": 4,
        "completion_note": "The naming conventions chapter was eye-opening.",
    },
    {
        "user_key": "ArjunHunter",
        "title": "Build a Working REST API Endpoint",
        "description": "Design, implement, and test one complete REST endpoint with validation.",
        "difficulty": "B", "category": "learning", "xp_reward": 400,
        "completed": True, "days_old": 3,
        "completion_note": "Built the quests endpoint. Pydantic validation is clean.",
    },
    {
        "user_key": "ArjunHunter",
        "title": "Study MongoDB Aggregation Pipelines",
        "description": "Learn $match, $group, $project, $sort. Build 3 working aggregations.",
        "difficulty": "C", "category": "learning", "xp_reward": 200,
        "completed": False, "days_old": 1,
    },
    {
        "user_key": "ArjunHunter",
        "title": "Complete LangChain Agent Tutorial",
        "description": "Build a working LangChain agent with at least 2 custom tools.",
        "difficulty": "B", "category": "learning", "xp_reward": 400,
        "completed": True, "days_old": 2,
        "completion_note": "The tool docstring writing is an art form.",
        "is_ai_generated": True,
        "ai_reason": "Hunter excels at learning. Pushing into AI tooling territory.",
    },

    # ── ArjunHunter: DISCIPLINE (weak — 1/4 = 25%) ──
    {
        "user_key": "ArjunHunter",
        "title": "Wake Up at 5am for 3 Consecutive Days",
        "description": "No alarms after the first. Train your body clock.",
        "difficulty": "B", "category": "discipline", "xp_reward": 400,
        "completed": False, "days_old": 5,
    },
    {
        "user_key": "ArjunHunter",
        "title": "No Social Media for 24 Hours",
        "description": "Delete apps for 24 hours. Replace the time with something real.",
        "difficulty": "D", "category": "discipline", "xp_reward": 100,
        "completed": True, "days_old": 4,
        "completion_note": "Weirdly peaceful after the first 2 hours.",
    },
    {
        "user_key": "ArjunHunter",
        "title": "Evening Journal — 30 Minutes",
        "description": "Write a full reflection on the day. No bullet points — complete sentences.",
        "difficulty": "E", "category": "discipline", "xp_reward": 50,
        "completed": False, "days_old": 2,
    },
    {
        "user_key": "ArjunHunter",
        "title": "Cold Shower Every Morning This Week",
        "description": "7 consecutive days of cold showers. Under 2 minutes each. No warm up.",
        "difficulty": "C", "category": "discipline", "xp_reward": 200,
        "completed": False, "days_old": 1,
    },

    # ── ArjunHunter: SOCIAL (0/2 = 0%) ──
    {
        "user_key": "ArjunHunter",
        "title": "Reach Out to 3 Old Contacts",
        "description": "Not a like or a reaction — a real message with a real question.",
        "difficulty": "D", "category": "social", "xp_reward": 100,
        "completed": False, "days_old": 3,
    },
    {
        "user_key": "ArjunHunter",
        "title": "Attend a Networking or Tech Event",
        "description": "In person or virtual. Speak to at least 2 new people.",
        "difficulty": "C", "category": "social", "xp_reward": 200,
        "completed": False, "days_old": 6,
    },

    # ── ArjunHunter: CREATIVITY (1/2 = 50%) ──
    {
        "user_key": "ArjunHunter",
        "title": "Design the App UI Mockup",
        "description": "Create a wireframe or mockup for the Solo Leveling app dashboard.",
        "difficulty": "C", "category": "creativity", "xp_reward": 200,
        "completed": True, "days_old": 4,
        "completion_note": "Used Figma. Really happy with the dark theme.",
    },
    {
        "user_key": "ArjunHunter",
        "title": "Write a Technical Blog Post",
        "description": "500+ words on something you learned this week. Publish it anywhere.",
        "difficulty": "B", "category": "creativity", "xp_reward": 400,
        "completed": False, "days_old": 2,
    },

    # ════════════════════════════════════════════════════════
    # NoviceHunter quests — PROGRESSING (4/5 = 80%)
    # Simple quests, mostly completed, few categories
    # ════════════════════════════════════════════════════════
    {
        "user_key": "NoviceHunter",
        "title": "Walk 8000 Steps Today",
        "description": "Consistent movement. Every step counts.",
        "difficulty": "E", "category": "fitness", "xp_reward": 50,
        "completed": True, "days_old": 6,
    },
    {
        "user_key": "NoviceHunter",
        "title": "Read for 20 Minutes Before Bed",
        "description": "Any book. No screens after. Build the habit.",
        "difficulty": "E", "category": "learning", "xp_reward": 50,
        "completed": True, "days_old": 5,
        "completion_note": "Reading Atomic Habits. Fitting.",
    },
    {
        "user_key": "NoviceHunter",
        "title": "Complete Python Basics Tutorial",
        "description": "Finish the official Python tutorial introduction.",
        "difficulty": "D", "category": "learning", "xp_reward": 100,
        "completed": True, "days_old": 4,
    },
    {
        "user_key": "NoviceHunter",
        "title": "10 Minutes of Meditation",
        "description": "Use any app or just silence. Focus on breathing.",
        "difficulty": "E", "category": "mindfulness", "xp_reward": 50,
        "completed": True, "days_old": 2,
        "completion_note": "Used Headspace. Fell asleep halfway but I'm counting it.",
    },
    {
        "user_key": "NoviceHunter",
        "title": "30 Pushups — Form Over Speed",
        "description": "Slow and controlled. 3 second down, 1 second up.",
        "difficulty": "E", "category": "fitness", "xp_reward": 50,
        "completed": False, "days_old": 1,
    },
]


# ════════════════════════════════════════════════════════════
# SEED FUNCTIONS
# ════════════════════════════════════════════════════════════
def reset_seed_data():
    """Remove all previously seeded test data."""
    print_section("Removing previous seed data...")
    emails = [u["email"] for u in USERS]

    users = list(db["users"].find({"email": {"$in": emails}}))
    user_ids = [str(u["_id"]) for u in users]

    deleted_users = db["users"].delete_many({"email": {"$in": emails}}).deleted_count
    deleted_quests = db["quests"].delete_many({"user_id": {"$in": user_ids}}).deleted_count
    deleted_reports = db["daily_reports"].delete_many({"user_id": {"$in": user_ids}}).deleted_count

    print_ok(f"Removed {deleted_users} users, {deleted_quests} quests, {deleted_reports} reports")


def seed_users() -> dict:
    """Create all test users. Returns {username: user_id} map."""
    print_section("Creating users...")
    user_map = {}

    for user_data in USERS:
        # Check if already exists
        existing = db["users"].find_one({"email": user_data["email"]})
        if existing:
            user_map[user_data["username"]] = str(existing["_id"])
            print_info(f"{user_data['username']} already exists — skipping")
            continue

        doc = {
            "username": user_data["username"],
            "email": user_data["email"],
            "hashed_password": hash_password(user_data["password"]),
            "level": user_data["level"],
            "total_xp": user_data["total_xp"],
            "rank": user_data["rank"],
            "streak_days": user_data["streak_days"],
            "created_at": user_data["created_at"],
        }

        result = db["users"].insert_one(doc)
        user_id = str(result.inserted_id)
        user_map[user_data["username"]] = user_id
        print_ok(f"{user_data['username']} created (ID: {user_id})")
        print(f"          Note: {user_data['_note']}")

    return user_map


def seed_quests(user_map: dict):
    """Create all test quests."""
    print_section("Creating quests...")

    xp_by_difficulty = {"E": 50, "D": 100, "C": 200, "B": 400, "A": 700, "S": 1200}
    counts = {}

    for q in QUESTS:
        username = q["user_key"]
        user_id = user_map.get(username)
        if not user_id:
            print(f"     ⚠️  No user found for {username} — skipping quest")
            continue

        created = days_ago(q["days_old"])
        expires = created + timedelta(hours=24)
        completed_at = None

        if q["completed"]:
            # Complete it a few hours after creation for realism
            completed_at = created + timedelta(hours=3)

        doc = {
            "user_id": user_id,
            "title": q["title"],
            "description": q.get("description", ""),
            "difficulty": q["difficulty"],
            "category": q["category"],
            "xp_reward": q.get("xp_reward", xp_by_difficulty[q["difficulty"]]),
            "is_completed": q["completed"],
            "is_ai_generated": q.get("is_ai_generated", False),
            "ai_reason": q.get("ai_reason"),
            "completion_note": q.get("completion_note"),
            "created_at": created,
            "expires_at": expires,
            "completed_at": completed_at,
        }

        db["quests"].insert_one(doc)
        status = "✅" if q["completed"] else "⏳"
        counts[username] = counts.get(username, 0) + 1

    for username, count in counts.items():
        print_ok(f"{count} quests created for {username}")


def print_summary(user_map: dict):
    """Print a clean summary with login credentials and data breakdown."""

    print_header("SEED COMPLETE — TEST DATA SUMMARY")

    for user_data in USERS:
        username = user_data["username"]
        user_id = user_map.get(username, "unknown")

        user_quests = list(db["quests"].find({"user_id": user_id}))
        total = len(user_quests)
        completed = sum(1 for q in user_quests if q.get("is_completed"))
        rate = round((completed / total * 100)) if total > 0 else 0

        by_cat = {}
        for q in user_quests:
            cat = q.get("category", "unknown")
            if cat not in by_cat:
                by_cat[cat] = {"done": 0, "total": 0}
            by_cat[cat]["total"] += 1
            if q.get("is_completed"):
                by_cat[cat]["done"] += 1

        print(f"""
  ┌─────────────────────────────────────────┐
  │  👤 {username:<37}│
  ├─────────────────────────────────────────┤
  │  Email    : {user_data['email']:<29}│
  │  Password : {user_data['password']:<29}│
  │  Level    : {str(user_data['level']):<29}│
  │  Rank     : {user_data['rank']:<29}│
  │  Streak   : {str(user_data['streak_days']) + ' days':<29}│
  │  Total XP : {str(user_data['total_xp']):<29}│
  ├─────────────────────────────────────────┤
  │  Quests   : {completed}/{total} completed ({rate}%){' ' * (19 - len(str(completed)) - len(str(total)) - len(str(rate)))}│""")

        for cat, data in sorted(by_cat.items()):
            cat_rate = round(data['done'] / data['total'] * 100)
            bar = "█" * (cat_rate // 10) + "░" * (10 - cat_rate // 10)
            line = f"  │    {cat:<12} {bar} {cat_rate:>3}% ({data['done']}/{data['total']})"
            print(f"{line:<46}│")

        print(f"  └─────────────────────────────────────────┘")

    print(f"""
  ┌─────────────────────────────────────────┐
  │  🧪 HOW TO TEST EACH FEATURE            │
  ├─────────────────────────────────────────┤
  │  Auth     → Login with credentials above│
  │  Quests   → GET /quests/ (see history)  │
  │  AI Quest → POST /ai/generate-quest     │
  │             (ArjunHunter → easier quest │
  │              NoviceHunter → harder push)│
  │  Daily    → POST /ai/daily-system       │
  │             (Arjun triggers struggling  │
  │              path + adjust_difficulty)  │
  │  Insights → GET /ai/insights            │
  └─────────────────────────────────────────┘
""")


# ════════════════════════════════════════════════════════════
# ENTRY POINT
# ════════════════════════════════════════════════════════════
def main():
    parser = argparse.ArgumentParser(description="Solo Leveling API seed script")
    parser.add_argument("--reset", action="store_true",
                       help="Wipe existing seed data before inserting")
    args = parser.parse_args()

    print_header("SOLO LEVELING API — SEED DATA")

    try:
        # Verify DB connection
        client.admin.command("ping")
        print_ok("Connected to MongoDB Atlas")
    except Exception as e:
        print(f"\n  ❌ Cannot connect to MongoDB: {e}")
        print("     Check your MONGODB_URL in .env")
        sys.exit(1)

    if args.reset:
        reset_seed_data()

    user_map = seed_users()
    seed_quests(user_map)
    print_summary(user_map)


if __name__ == "__main__":
    main()