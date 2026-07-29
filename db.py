"""
Gym Management System — Database Instance

Single Flask-SQLAlchemy instance shared across all models and routes.
The SQLite database file (gym.db) is created automatically on first run.
"""

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
