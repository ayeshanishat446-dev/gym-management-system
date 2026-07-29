"""
Gym Management System — Application Configuration

Self-contained configuration. No external API keys or environment variables
are required. The database is a local SQLite file (gym.db) created automatically.
"""

import os


class Config:
    """Flask application configuration."""

    SECRET_KEY = os.environ.get("FLASK_SECRET_KEY", "gym-management-secret-key-2024")

    # SQLite database — created automatically in the project directory
    BASE_DIR = os.path.abspath(os.path.dirname(os.path.dirname(__file__) if "__file__" in dir() else "."))
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL",
        "sqlite:///" + os.path.join(os.path.dirname(os.path.abspath(__file__)), "gym.db"),
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Pagination defaults
    MEMBERS_PER_PAGE = 8
    TRAINERS_PER_PAGE = 8
    PAYMENTS_PER_PAGE = 10
    ATTENDANCE_PER_PAGE = 15

    # Gym defaults
    DEFAULT_CURRENCY = "$"
