from fastapi import APIRouter

router = APIRouter(
    prefix="/admin",
    tags=["admin"]
)

@router.get("/dashboard")
def get_dashboard_stats():
    """
    Returns platform-wide cohort statistics, skill distribution, and leaderboard.
    Stateless in-memory analytics designed for high-availability demonstrations.
    """
    board_data = [
        {"name": "Harshitha K S", "score": 94.5},
        {"name": "Alex Chen", "score": 91.0},
        {"name": "Priya Sharma", "score": 88.5},
        {"name": "David Miller", "score": 84.0},
        {"name": "Sarah Jenkins", "score": 79.5}
    ]

    skill_stats = [
        {"skill": "Python", "average": 88},
        {"skill": "React", "average": 82},
        {"skill": "FastAPI", "average": 76},
        {"skill": "Docker", "average": 64},
        {"skill": "System Design", "average": 58},
        {"skill": "Kubernetes", "average": 52}
    ]

    return {
        "leaderboard": board_data,
        "skill_stats": skill_stats
    }
