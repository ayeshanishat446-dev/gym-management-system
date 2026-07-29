"""
Gym Management System — Application Entry Point

Creates and configures the Flask app, initializes the SQLite database,
creates all tables, seeds sample data on first run, and starts the server.

Run with: python app.py
No API keys, environment variables, or cloud database required.
"""

from flask import Flask
from config import Config
from db import db
from routes import register_routes
from seed import seed_database


def create_app():
    """Create and configure the Flask application."""
    app = Flask(__name__)
    app.config.from_object(Config)

    # Initialize the SQLite database
    db.init_app(app)

    # Create all tables and seed sample data on first run
    with app.app_context():
        db.create_all()
        seed_database()

    # Register all routes
    register_routes(app)

    return app


app = create_app()


if __name__ == "__main__":
    print("=" * 50)
    print("  Gym Management System")
    print("  Running on http://0.0.0.0:5000")
    print("  Login: admin / admin123")
    print("  Database: SQLite (gym.db)")
    print("=" * 50)

    app.run(host="0.0.0.0", port=5000, debug=True)
