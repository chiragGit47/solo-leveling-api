from typing import TypedDict, List, Optional
from datetime import datetime, timedelta
import ollama
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import StateGraph, END
from pymongo import MongoClient
from bson import ObjectId
from dotenv import load_dotenv
import os

load_dotenv()

_client = MongoClient(os.getenv("MONGODB_URL"))
_db = _client[os.getenv("DATABASE_NAME", "solo_leveling")]


def _llm_invoke(messages: list) -> str:
    """Direct ollama call replacing ChatOllama."""
    formatted = []
    for m in messages:
        if hasattr(m, 'content'):          # LangChain message object
            role = m.__class__.__name__.replace('Message','').lower()
            role = "user" if role == "human" else role
            formatted.append({"role": role, "content": m.content})
        else:
            formatted.append(m)

    response = ollama.chat(model="llama3.2:3b", messages=formatted)
    return response["message"]["content"]

class DailySystemState(TypedDict):

    # Input
    user_id: str
    username: str

    # Fetched from MongoDB by node 1
    user_stats: dict
    recent_quests: List[dict]
    habit_logs: List[dict]

    # Set by node 2 (LLM analysis)
    performance_score: float       # 0.0 to 1.0
    weak_categories: List[str]
    strong_categories: List[str]
    performance_summary: str

    # Set by node 3 (pure logic)
    is_struggling: bool

    # Set by node 4a or 4b (LLM)
    daily_briefing: str
    difficulty_adjustment: Optional[str]
    recommendations: List[str]

    # Set by node 5
    report_id: Optional[str]


def fetch_user_data(state : DailySystemState) ->dict:
    """
    Fetches all data needed for analysis.
    Returns only the fields it populates — LangGraph merges the rest.
    """

    print("📊 [Node 1] Fetching hunter data from MongoDB...")
    user_id = state["user_id"]
    week_ago = datetime.utcnow() - timedelta(days=7)


    user = _db["users"].find_one({"_id": ObjectId(user_id)})
    if not user:
        # Even errors flow through state — they don't crash the graph
        return {
            "user_stats": {},
            "recent_quests": [],
            "habit_logs": [],
        }

    # Fetch recent quests
    recent_quests = list(_db["quests"].find({
        "user_id": user_id,
        "created_at": {"$gte": week_ago}
    }))

    for q in recent_quests:
        q["id"] = str(q["_id"])
        del q["_id"]

    habit_logs = list(_db.get_collection("habits").find({
        "user_id": user_id,
        "logged_at": {"$gte": week_ago}
    })) if "habits" in _db.list_collection_names() else []

    user_stats = {
        "username": user.get("username"),
        "level": user.get("level", 1),
        "total_xp": user.get("total_xp", 0),
        "rank": user.get("rank", "E-rank Hunter"),
        "streak_days": user.get("streak_days", 0),
    }

    print(f"   Found {len(recent_quests)} quests, {len(habit_logs)} habit logs")
    return {
        "user_stats": user_stats,
        "recent_quests": recent_quests,
        "habit_logs": habit_logs,
    }

def analyze_performance(state: DailySystemState) -> dict:
    """
    LLM analyzes the hunter's recent quest completion patterns.
    Outputs: performance_score, weak/strong categories, summary.
    """
    print("🧠 [Node 2] LLM analyzing performance patterns...")

    quests = state["recent_quests"]
    user_stats = state["user_stats"]

    if not quests:
        return {
            "performance_score": 0.5,
            "weak_categories": [],
            "strong_categories": [],
            "performance_summary": "Hunter is new. No performance data yet.",
        }
    
    completed = sum(1 for q in quests if q.get("is_completed"))
    total = len(quests)
    completion_rate = round((completed / total) * 100) if total > 0 else 0

    by_cat = {}
    for q in quests:
        cat = q.get("category", "unknown")
        if cat not in by_cat:
            by_cat[cat] = {"done": 0, "total": 0}
        by_cat[cat]["total"] += 1
        if q.get("is_completed"):
            by_cat[cat]["done"] += 1
    
    cat_breakdown = "\n".join(
        f"  {cat}: {v['done']}/{v['total']} completed"
        for cat, v in by_cat.items()
    )

    prompt = f"""You are analyzing a hunter's performance data. Respond ONLY with valid JSON.

Hunter: {user_stats.get('username')}, Level {user_stats.get('level')}, {user_stats.get('rank')}
Overall last 7 days: {completed}/{total} quests completed ({completion_rate}%)
By category:
{cat_breakdown}

Return this exact JSON structure (no extra text, no markdown):
{{
  "performance_score": <float 0.0 to 1.0>,
  "weak_categories": ["list of categories with < 50% completion"],
  "strong_categories": ["list of categories with >= 75% completion"],
  "summary": "<2 sentence analysis of this hunter's week>"
}}"""
    
    response = _llm_invoke([HumanMessage(content=prompt)])

    try:
        import json
        # Strip any accidental markdown fences
        clean = response.content.strip().replace("```json", "").replace("```", "")
        analysis = json.loads(clean)
    except Exception:
        # If LLM returns bad JSON, use safe defaults
        # Never let a parse error crash the whole graph
        analysis = {
            "performance_score": completion_rate / 100,
            "weak_categories": [],
            "strong_categories": [],
            "summary": f"Completed {completed} of {total} quests this week.",
        }

    print(f"   Performance score: {analysis['performance_score']}")
    print(f"   Weak areas: {analysis['weak_categories']}")

    return {
        "performance_score": analysis["performance_score"],
        "weak_categories": analysis["weak_categories"],
        "strong_categories": analysis["strong_categories"],
        "performance_summary": analysis["summary"],
    }

def check_struggling(state: DailySystemState) -> dict:
    """
    Determines if the hunter is struggling based on score.
    This drives the conditional routing after this node.
    """
    print("⚖️  [Node 3] Evaluating hunter status...")

    score = state.get("performance_score", 0.5)
    streak = state.get("user_stats", {}).get("streak_days", 0)

    # Struggling = low completion rate OR streak broken for 3+ days
    is_struggling = score < 0.4 or streak == 0

    status = "STRUGGLING" if is_struggling else "PROGRESSING"
    print(f"   Hunter status: {status} (score={score}, streak={streak})")

    return {"is_struggling": is_struggling}

def adjust_difficulty(state: DailySystemState) -> dict:
    """
    If the hunter is struggling, lower their next quest difficulty
    and generate an encouraging message. Then flow into briefing.
    """
    print("🔧 [Node 4a] Hunter struggling — adjusting difficulty...")

    user_id = state["user_id"]
    username = state.get("user_stats", {}).get("username", "Hunter")
    score = state.get("performance_score", 0)

    # Downgrade pending AI-generated quests to easier difficulty
    # Only touch quests that haven't been completed yet
    pending_quests = list(_db["quests"].find({
        "user_id": user_id,
        "is_completed": False,
        "is_ai_generated": True,
        "difficulty": {"$in": ["B", "A", "S"]}  # only downgrade hard ones
    }))

    downgrade_map = {"S": "A", "A": "B", "B": "C"}
    adjusted_count = 0

    for quest in pending_quests:
        old_diff = quest["difficulty"]
        new_diff = downgrade_map.get(old_diff, old_diff)
        new_xp = {"C": 200, "B": 400, "A": 700}.get(new_diff, quest["xp_reward"])

        _db["quests"].update_one(
            {"_id": quest["_id"]},
            {"$set": {
                "difficulty": new_diff,
                "xp_reward": new_xp,
                "adjusted_by_system": True
            }}
        )
        adjusted_count += 1

    prompt = f"""You are the Solo Leveling System speaking directly to a hunter named {username}.
They are struggling this week (completion rate: {round(score * 100)}%).
Write a SHORT (3 sentences max), firm but encouraging message about their difficulty being adjusted.
Tone: calm, authoritative, slightly ominous. No markdown. Plain text only."""

    response = _llm_invoke([HumanMessage(content=prompt)])
    adjustment_msg = response.content.strip()

    if adjusted_count > 0:
        adjustment_msg += f"\n\n[SYSTEM: {adjusted_count} pending quest(s) recalibrated to match your current capacity.]"

    print(f"   Adjusted {adjusted_count} pending quests")
    return {"difficulty_adjustment": adjustment_msg}

def generate_briefing(state: DailySystemState) -> dict:
    """
    Generates the daily briefing — the hunter's morning report.
    Uses everything the previous nodes put in state.
    """
    print("📜 [Node 4b] Generating daily briefing...")

    stats = state.get("user_stats", {})
    performance_summary = state.get("performance_summary", "")
    weak = state.get("weak_categories", [])
    strong = state.get("strong_categories", [])
    is_struggling = state.get("is_struggling", False)
    adjustment = state.get("difficulty_adjustment", "")

    context = f"""
Hunter: {stats.get('username')}, Level {stats.get('level')}, {stats.get('rank')}
Streak: {stats.get('streak_days')} days
Performance this week: {performance_summary}
Strong areas: {', '.join(strong) if strong else 'none yet'}
Weak areas: {', '.join(weak) if weak else 'none identified'}
Status: {'STRUGGLING — quests have been adjusted' if is_struggling else 'PROGRESSING'}
{adjustment if adjustment else ''}
"""
    
    prompt = f"""You are the System delivering a hunter's daily briefing in the world of Solo Leveling.
Write a daily report with these exact sections:

DAILY SYSTEM BRIEFING — [today's date]
STATUS: [one line]
WEEKLY ANALYSIS: [2-3 sentences]
FOCUS FOR TODAY: [1-2 sentences about what to prioritize]
SYSTEM MESSAGE: [1 powerful motivational sentence in the System's voice]

Keep it concise and impactful. No markdown symbols. Plain text only.
Hunter context:
{context}"""

    response = _llm_invoke([HumanMessage(content=prompt)])
    briefing = response.content.strip()

    rec_prompt = f"""Based on this hunter's data, list exactly 3 specific action recommendations for today.
Format: plain numbered list, one sentence each, no extra text.
Hunter context: {context}"""
    
    rec_response = _llm_invoke([HumanMessage(content=rec_prompt)])
    recommendations = [
        line.strip() for line in rec_response.content.strip().split("\n")
        if line.strip() and line.strip()[0].isdigit()
    ]

    print("   Briefing generated.")
    return {
        "daily_briefing": briefing,
        "recommendations": recommendations[:3],
    }

def save_report(state: DailySystemState) -> dict:
    """Persists the daily report so the frontend can fetch it."""
    print("💾 [Node 5] Saving daily report...")

    report = {
        "user_id": state["user_id"],
        "generated_at": datetime.utcnow(),
        "performance_score": state.get("performance_score", 0),
        "is_struggling": state.get("is_struggling", False),
        "daily_briefing": state.get("daily_briefing", ""),
        "difficulty_adjustment": state.get("difficulty_adjustment"),
        "recommendations": state.get("recommendations", []),
        "weak_categories": state.get("weak_categories", []),
        "strong_categories": state.get("strong_categories", []),
    }

    result = _db["daily_reports"].insert_one(report)
    report_id = str(result.inserted_id)

    print(f"   Report saved: {report_id}")
    return {"report_id": report_id}

def route_after_check(state: DailySystemState) -> str:
    """
    Returns the name of the next node to run.
    LangGraph uses this string to pick the edge.
    """
    if state.get("is_struggling"):
        return "adjust_difficulty"   # → node 4a
    return "generate_briefing"

def build_daily_system() -> StateGraph:
    # Create the graph with our state definition
    workflow = StateGraph(DailySystemState)

    # Add every node — string name maps to function
    workflow.add_node("fetch_user_data", fetch_user_data)
    workflow.add_node("analyze_performance", analyze_performance)
    workflow.add_node("check_struggling", check_struggling)
    workflow.add_node("adjust_difficulty", adjust_difficulty)
    workflow.add_node("generate_briefing", generate_briefing)
    workflow.add_node("save_report", save_report)

    # Set the entry point — where the graph starts
    workflow.set_entry_point("fetch_user_data")

    # Add linear edges (always go to the next node)
    workflow.add_edge("fetch_user_data", "analyze_performance")
    workflow.add_edge("analyze_performance", "check_struggling")

    workflow.add_conditional_edges(
        "check_struggling",          
        route_after_check,           
        {
            "adjust_difficulty": "adjust_difficulty",    
            "generate_briefing": "generate_briefing",   
        }
    )

    workflow.add_edge("adjust_difficulty", "generate_briefing")

    workflow.add_edge("generate_briefing", "save_report")
    workflow.add_edge("save_report", END)

    return workflow.compile()

daily_system_graph = build_daily_system()


