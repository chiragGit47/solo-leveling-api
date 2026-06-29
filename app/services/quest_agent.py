from langchain_core.tools import tool
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage, ToolMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
import ollama
import json
from app.services.ai_tools import QUEST_AGENT_TOOLS


def _run_agent_loop(user_input: str) -> str:
    """
    Manual ReAct loop using ollama package directly.
    This bypasses langchain-ollama version issues entirely
    while keeping the same tool-calling behavior.
    """

    # Build tool schemas for Ollama's tool-calling format
    tools_schema = []
    tool_map = {}

    for t in QUEST_AGENT_TOOLS:
        tool_map[t.name] = t
        tools_schema.append({
            "type": "function",
            "function": {
                "name": t.name,
                "description": t.description,
                "parameters": t.args_schema.schema() if hasattr(t, 'args_schema') else {
                    "type": "object",
                    "properties": {}
                }
            }
        })

    system_prompt = """You are the SYSTEM — an intelligent quest assignment AI
from the world of Solo Leveling. Your purpose is to analyze a hunter's current
stats and history, then assign one perfectly calibrated quest.

RULES:
1. Always call get_user_stats first to understand the hunter.
2. Always call get_recent_quests to see their recent performance.
3. If failing a category, assign an easier quest in that category.
4. If excelling, push them with a harder quest in a weak area.
5. Quest titles must feel epic — Solo Leveling style.
6. Match XP to difficulty: E=50, D=100, C=200, B=400, A=700, S=1200.
7. Always call save_quest_to_db at the end.
8. Never assign S-rank to anyone below level 8."""

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_input}
    ]

    print("\n🔁 Agent loop starting...")
    max_iterations = 6

    for i in range(max_iterations):
        print(f"\n[Iteration {i+1}]")

        response = ollama.chat(
            model="llama3.2:3b",
            messages=messages,
            tools=tools_schema
        )

        msg = response["message"]
        messages.append({"role": "assistant", "content": msg.get("content", ""), "tool_calls": msg.get("tool_calls", [])})

        # If no tool calls, the agent is done
        if not msg.get("tool_calls"):
            print(f"💬 Final answer: {msg.get('content', '')[:100]}...")
            return msg.get("content", "Quest generation complete.")

        # Execute each tool call
        for tc in msg["tool_calls"]:
            fn_name = tc["function"]["name"]
            fn_args = tc["function"]["arguments"]

            print(f"🔧 Tool call: {fn_name}({fn_args})")

            if fn_name not in tool_map:
                result = f"Unknown tool: {fn_name}"
            else:
                try:
                    # Parse args if they came as a string
                    if isinstance(fn_args, str):
                        fn_args = json.loads(fn_args)
                    result = tool_map[fn_name].invoke(fn_args)
                except Exception as e:
                    result = f"Tool error: {str(e)}"

            print(f"📋 Result: {str(result)[:150]}...")

            # Feed tool result back to the agent
            messages.append({
                "role": "tool",
                "content": str(result),
                "name": fn_name
            })

    return "Quest generation complete. Check your quest list."


async def run_quest_agent(user_input: str) -> str:
    """
    Async wrapper so FastAPI can await it.
    Runs the sync agent loop in a thread pool to not block the server.
    """
    import asyncio
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, _run_agent_loop, user_input)