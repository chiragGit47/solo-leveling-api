from pydantic import BaseModel, Field
from typing import Optional, List
from enum import Enum
from datetime import datetime

class QuestDifficulty(str, Enum):
    """
    An Enum means this field can ONLY be one of these values.
    If the frontend sends "ULTRA_HARD", Pydantic rejects it.
    Using str as a parent makes it serialize to a string in JSON.
    """
    E = "E"      # Beginner quests — 50 XP
    D = "D"      # Easy — 100 XP
    C = "C"      # Medium — 200 XP
    B = "B"      # Hard — 400 XP
    A = "A"      # Very hard — 700 XP
    S = "S"      # Extreme — 1200 XP

class QuestCategory(str, Enum):
    FITNESS = "fitness"
    LEARNING = "learning"
    DISCIPLINE = "discipline"
    SOCIAL = "social"
    CREATIVITY = "creativity"
    MINDFULNESS = "mindfulness"

class QuestCreate(BaseModel):
    """Used when a user manually creates a custom quest."""
    title: str = Field(min_length=5, max_length=100)
    description: Optional[str] = Field(default=None, max_length=500)
    difficulty: QuestDifficulty
    category: QuestCategory
    xp_reward: int = Field(ge=10, le=2000)  # ge = greater or equal, le = less or equal
    due_hours: Optional[int] = Field(
        default=24,
        ge=1,
        le=168,  # max 1 week
        description="Hours from now until this quest expires"
    )

class QuestComplete(BaseModel):
    """Sent when a user marks a quest as done."""
    completion_note: Optional[str] = Field(
        default=None,
        max_length=300,
        description="Optional reflection from the hunter"
    )

class QuestResponse(BaseModel):
    """Full quest object returned to the frontend."""
    id: str
    title: str
    description: Optional[str]
    difficulty: QuestDifficulty
    category: QuestCategory
    xp_reward: int
    is_completed: bool = False
    is_ai_generated: bool = False
    created_at: datetime
    expires_at: Optional[datetime]
    completed_at: Optional[datetime] = None