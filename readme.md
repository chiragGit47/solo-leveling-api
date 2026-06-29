# 🗡️ Solo Leveling Growth System

> An AI-powered personal growth engine inspired by the Solo Leveling manhwa.
> The System analyzes your habits, assigns personalized quests, tracks XP progression,
> and adapts to your performance — just like the System in the story.

---

## What it does

Most productivity apps give everyone the same experience. This one doesn't.

The AI agent fetches your actual quest history, analyzes your completion patterns
across categories (fitness, learning, discipline, creativity), and reasons about
what challenge you specifically need right now. A hunter failing fitness quests
gets an easier fitness quest to rebuild momentum. A hunter dominating learning
gets pushed into untouched territory.

The Daily System runs a full multi-node analysis of your week, generates a
personalized briefing, and automatically adjusts quest difficulty if you're
struggling — without you asking.

---

## Tech Stack

| Layer | Technology |
|---|---|
| API | FastAPI (Python) — async, Pydantic validation, auto-docs |
| Database | MongoDB Atlas — documents, Motor async driver |
| Auth | JWT tokens, bcrypt password hashing |
| AI Agent | LangChain — custom tools, reasoning loop |
| AI Workflow | LangGraph — stateful multi-node daily analysis |
| Local LLM | Ollama (llama3.2:3b) — runs entirely on device |
| Deployment | Docker — containerized for AWS ECS |

---


## Architecture

React Native App (coming)

↓

FastAPI Backend

├── Auth Router      → JWT register/login

├── Quests Router    → CRUD + completion

└── AI Router

├── /generate-quest  → LangChain Agent

│   ├── Tool: get_user_stats

│   ├── Tool: get_recent_quests

│   ├── Tool: get_weak_areas

│   └── Tool: save_quest_to_db

└── /daily-system    → LangGraph Workflow

├── Node 1: fetch_user_data

├── Node 2: analyze_performance (LLM)

├── Node 3: check_struggling (logic)

├── Node 4a: adjust_difficulty (conditional)

├── Node 4b: generate_briefing (LLM)

└── Node 5: save_report

↓

MongoDB Atlas

---

## Quickstart

### Prerequisites
- Python 3.11+
- MongoDB Atlas account (free tier works)
- [Ollama](https://ollama.com) with `llama3.2:3b` pulled

### Setup

```bash
# Clone and enter
git clone https://github.com/yourusername/solo-leveling-api
cd solo-leveling-api

# Virtual environment
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your MongoDB URL and JWT secret

# Seed test data
python scripts/seed_data.py

# Start Ollama in a separate terminal
ollama serve

# Start the API
python -m uvicorn app.main:app --reload
```

Open `http://localhost:8000/docs` to explore the interactive API.

### Test credentials (after seeding)

| User | Email | Password | Profile |
|---|---|---|---|
| ArjunHunter | arjun@solo.com | Hunter@123 | Level 4, struggling with fitness |
| NoviceHunter | novice@solo.com | Hunter@123 | Level 1, progressing well |

---

## Key API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/auth/register` | Register new hunter |
| POST | `/auth/login` | Login, receive JWT |
| GET | `/quests/` | List quests with filters |
| POST | `/quests/` | Create quest manually |
| POST | `/quests/{id}/complete` | Complete quest, earn XP |
| GET | `/ai/insights` | Instant performance snapshot |
| POST | `/ai/generate-quest` | AI generates personalized quest |
| POST | `/ai/daily-system` | Full LangGraph daily analysis |

---

## Game Mechanics

**XP & Leveling**

Level 1:    0 XP      (E-rank Hunter)

Level 2:  500 XP      (E-rank Hunter)

Level 3: 1200 XP      (D-rank Hunter)

Level 5: 4000 XP      (C-rank Hunter)

Level 8: 15000 XP     (A-rank Hunter)

Level 10: 30000 XP    (S-rank Hunter)

**Quest Difficulties**
E-rank →  50 XP    D-rank → 100 XP    C-rank → 200 XP

B-rank → 400 XP    A-rank → 700 XP    S-rank → 1200 XP

**Streak Bonus:** Each consecutive active day adds 5% XP (up to 50% bonus)

---

## Roadmap

- [ ] React Native frontend (Expo)
- [ ] AWS deployment (ECS + CloudFront)
- [ ] Google Play release
- [ ] Habit tracking module
- [ ] Push notifications for quest expiry
- [ ] Social features — leaderboard, guild quests
- [ ] LangGraph multi-agent coaching system
- [ ] RAG memory — AI remembers your long-term patterns

---

## Project Structure
solo-leveling-api/

├── app/

│   ├── main.py                 # App entry point + lifespan

│   ├── core/

│   │   ├── security.py         # JWT + bcrypt

│   │   └── dependencies.py     # get_current_user dependency

│   ├── db/

│   │   └── mongo.py            # Async MongoDB connection

│   ├── models/

│   │   ├── user.py             # Pydantic schemas

│   │   └── quest.py

│   ├── routers/

│   │   ├── auth.py             # Register + login

│   │   ├── quests.py           # Quest CRUD

│   │   └── ai.py               # AI endpoints

│   └── services/

│       ├── xp_engine.py        # Level + XP calculations

│       ├── ai_tools.py         # LangChain tools

│       ├── quest_agent.py      # LangChain agent loop

│       └── daily_system.py     # LangGraph workflow

├── scripts/

│   └── seed_data.py            # Test data generator

├── .env.example

├── .gitignore

├── Dockerfile

├── requirements.txt

└── README.md

---

Built during a notice period. Growth doesn't pause. 🗡️