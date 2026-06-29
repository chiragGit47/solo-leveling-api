from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from app.core.dependencies import get_current_user
from app.services.quest_agent import run_quest_agent
from app.services.daily_system import daily_system_graph, DailySystemState

router = APIRouter(prefix="/ai", tags=["🤖 AI System"])

class GenerateQuestRequest(BaseModel):
    focus: str = "balanced"

@router.post("/generate-quest")
async def generate_quest(
    request: GenerateQuestRequest,
    current_user: dict = Depends(get_current_user)
):
    user_id = current_user["id"]
    username = current_user["username"]

    agent_input = (
        f"Generate a quest for hunter with user_id: {user_id}. "
        f"Hunter username: {username}. "
        f"Focus hint: {request.focus}. "
        f"Use tools to research this hunter then save the perfect quest."
    )

    try:
        # Call the new function directly
        output = await run_quest_agent(agent_input)

        return {
            "message": "The System has spoken. A new quest has been assigned.",
            "agent_output": output,
            "hunter": username,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"The System encountered an error: {str(e)}")
    
@router.get("/insights")
async def get_insights(current_user: dict = Depends(get_current_user)):
    """
    Quick insights without the full agent loop.
    Returns a snapshot of the hunter's performance.
    No AI call needed — just data.
    """
    from app.services.ai_tools import get_user_stats, get_recent_quests, get_weak_areas
    user_id = current_user["id"]

    stats = get_user_stats.invoke({"user_id": user_id})
    recent = get_recent_quests.invoke({"user_id": user_id})
    weak = get_weak_areas.invoke({"user_id": user_id})

    return {
        "stats": stats,
        "recent_performance": recent,
        "weak_areas": weak,
    }


@router.post("/daily-system")
async def run_daily_system(
    current_user: dict = Depends(get_current_user)
):
    """
    Runs the Daily System — a full LangGraph analysis of your week.
    Analyzes performance, detects struggles, adjusts difficulty if needed,
    and generates a personalized daily briefing.

    Takes 20-40 seconds — multiple LLM calls are happening in sequence.
    Watch your terminal to see each node execute live.
    """
    print(f"\n{'='*50}")
    print(f"🌅 DAILY SYSTEM ACTIVATED for {current_user['username']}")
    print(f"{'='*50}\n")

    # Build the initial state — only input fields needed
    # All other fields get filled in by the nodes
    initial_state: DailySystemState = {
        "user_id": current_user["id"],
        "username": current_user["username"],
        "user_stats": {},
        "recent_quests": [],
        "habit_logs": [],
        "performance_score": 0.5,
        "weak_categories": [],
        "strong_categories": [],
        "performance_summary": "",
        "is_struggling": False,
        "daily_briefing": "",
        "difficulty_adjustment": None,
        "recommendations": [],
        "report_id": None,
    }

    try:
        # ainvoke runs the entire graph asynchronously
        # The graph handles node sequencing internally
        final_state = await daily_system_graph.ainvoke(initial_state)

        return {
            "message": "Daily System analysis complete.",
            "report_id": final_state.get("report_id"),
            "daily_briefing": final_state.get("daily_briefing"),
            "performance_score": final_state.get("performance_score"),
            "is_struggling": final_state.get("is_struggling"),
            "difficulty_adjusted": final_state.get("difficulty_adjustment") is not None,
            "recommendations": final_state.get("recommendations", []),
            "weak_categories": final_state.get("weak_categories", []),
            "strong_categories": final_state.get("strong_categories", []),
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Daily System error: {str(e)}"
        )