from enum import Enum 

# XP thresholds for each level (index = level number)
# Level 1 needs 0 XP, level 2 needs 500, level 3 needs 1200, etc.
LEVEL_THRESHOLDS = [
    0,      # Level 1
    500,    # Level 2
    1200,   # Level 3
    2400,   # Level 4
    4000,   # Level 5
    6500,   # Level 6
    10000,  # Level 7
    15000,  # Level 8
    22000,  # Level 9
    30000,  # Level 10 — S-rank
]

RANK_NAMES = {
    1: "E-rank Hunter",
    2: "E-rank Hunter",
    3: "D-rank Hunter",
    4: "D-rank Hunter",
    5: "C-rank Hunter",
    6: "C-rank Hunter",
    7: "B-rank Hunter",
    8: "A-rank Hunter",
    9: "A-rank Hunter",
    10: "S-rank Hunter",
}


def calculate_level(total_xp: int) -> int:
    """
    Given a total XP number, return what level that maps to.
    We walk backwards through the thresholds to find the highest
    level the user has reached.
    """

    for level in range(len(LEVEL_THRESHOLDS) -1,0,-1):
        if total_xp >= LEVEL_THRESHOLDS[level]:
            return level + 1
    return 1

def xp_to_next_level(total_xp: int) -> int:
    """How much more XP until the next level?"""
    current_level = calculate_level(total_xp)
    if current_level >= len(LEVEL_THRESHOLDS):
        return 0  # Already at max level
    next_threshold = LEVEL_THRESHOLDS[current_level]
    return next_threshold - total_xp

def get_rank_name(level: int) -> str:
    """Returns the Solo Leveling style rank name for a given level."""
    return RANK_NAMES.get(level, "S-rank Hunter")

def calculate_quest_xp(base_xp: int, streak_days: int) -> int:
    """
    Streak bonus: each consecutive day adds 5% more XP, up to 50%.
    This is how you make daily habits feel rewarding.
    """
    bonus_multiplier = min(1 + (streak_days * 0.05), 1.5)
    return int(base_xp * bonus_multiplier)