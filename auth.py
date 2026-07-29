"""
Gym Management System — Authentication Decorator

Provides a login_required decorator that checks for an admin session.
Redirects unauthenticated users to the login page with a flash message.
"""

from functools import wraps
from flask import session, redirect, url_for, flash


def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "admin_id" not in session:
            flash("Please log in to access this page.", "error")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated_function
