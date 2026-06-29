from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from datetime import datetime

class UserCreate(BaseModel):
    """ 
    what we expect when someone register
    pydentic will reject the request if any feild does'nt match.
    """

    username : str = Field(
        min_length=3, max_length=50, description="unique hunter name "
    )

    email : EmailStr

    password : str = Field(
        min_length=8 , description="willbe stored hashed before storage, never stored raw"
    )

class UserLogin(BaseModel):
    """What we expect when someone logs in."""
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    """
    What we send back to the frontend.
    Notice: no password field here. It can never leak out.
    """
    id: str
    username: str
    email: EmailStr
    level: int = 1
    total_xp: int = 0
    created_at: datetime

    # This tells Pydantic to read from MongoDB documents
    # (which use different internal naming). Ignore for now,
    # we'll explain this when we connect the database.
    model_config = {"from_attributes": True}


class UserStats(BaseModel):
    """A lighter response for the stats panel in the app."""
    username: str
    level: int
    total_xp: int
    xp_to_next_level: int
    current_streak: int  # days in a row with activity
    rank: Optional[str] = None  # "E-rank Hunter", "S-rank", etc.

class UserInDB(BaseModel):
    """
    The full user document as stored in MongoDB.
    Contains hashed_password — this model NEVER leaves the server.
    It's only used internally when reading from the database.
    """
    id: Optional[str] = None
    username: str
    email: str
    hashed_password: str
    level: int = 1
    total_xp: int = 0
    streak_days: int = 0
    created_at: datetime = None

    model_config = {"from_attributes": True}