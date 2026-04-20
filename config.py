import os

class Config:
    """Application configuration."""
    SECRET_KEY = os.environ.get('SECRET_KEY', 'study-planner-secret-key-2026')

    # SQLite Database — stored in project root
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    DB_PATH = os.path.join(BASE_DIR, 'study_planner.db')

    # Pomodoro defaults (minutes)
    POMODORO_WORK = 25
    POMODORO_BREAK = 5
    POMODORO_LONG_BREAK = 15

    # Scheduler weights
    PRIORITY_WEIGHT = 0.4
    DEADLINE_WEIGHT = 0.4
    EFFORT_WEIGHT = 0.2
