"""
Gym Management System — Utility Functions

Helpers for formatting, pagination, chart data generation, and common
calculations. Compatible with SQLAlchemy model objects (attribute access).
"""

from datetime import datetime, date, timedelta
from collections import OrderedDict
import random


def format_currency(amount, currency="$"):
    """Format a number as a currency string."""
    try:
        return f"{currency}{float(amount):,.2f}"
    except (ValueError, TypeError):
        return f"{currency}0.00"


def format_date(date_val, fmt="%b %d, %Y"):
    """Format a date object or ISO date string into a human-readable format."""
    if not date_val:
        return "N/A"
    try:
        if isinstance(date_val, str):
            dt = datetime.fromisoformat(date_val.replace("Z", "+00:00"))
            return dt.strftime(fmt)
        elif isinstance(date_val, (date, datetime)):
            return date_val.strftime(fmt)
    except (ValueError, AttributeError):
        pass
    return str(date_val)


def get_pagination_meta(total, page, per_page):
    """Return pagination metadata for templates."""
    if total is None:
        total = 0
    total = int(total)
    pages = max(1, (total + per_page - 1) // per_page)
    page = max(1, min(page, pages))
    has_prev = page > 1
    has_next = page < pages
    prev_page = page - 1 if has_prev else 1
    next_page = page + 1 if has_next else pages

    return {
        "total": total,
        "page": page,
        "pages": pages,
        "per_page": per_page,
        "has_prev": has_prev,
        "has_next": has_next,
        "prev_page": prev_page,
        "next_page": next_page,
    }


def get_attendance_chart_data(attendance_records, days=7):
    """
    Build last-N-days attendance counts for the dashboard chart.
    Accepts SQLAlchemy Attendance model objects.
    Returns (labels, values) lists.
    """
    today = date.today()
    date_counts = OrderedDict()
    for i in range(days - 1, -1, -1):
        d = today - timedelta(days=i)
        date_counts[d.isoformat()] = 0

    for record in attendance_records:
        d = record.attendance_date
        if d:
            d_str = d.isoformat() if isinstance(d, date) else str(d)[:10]
            if d_str in date_counts:
                date_counts[d_str] += 1

    labels = []
    values = []
    for d_str, count in date_counts.items():
        try:
            dt = datetime.fromisoformat(d_str)
            labels.append(dt.strftime("%a %m/%d"))
        except ValueError:
            labels.append(d_str)
        values.append(count)

    return labels, values


def get_revenue_chart_data(payments, months=6):
    """
    Build last-N-months revenue for the dashboard chart.
    Accepts SQLAlchemy Payment model objects.
    Returns (labels, values) lists.
    """
    today = date.today()
    month_totals = OrderedDict()
    for i in range(months - 1, -1, -1):
        m = today - timedelta(days=i * 30)
        key = m.strftime("%Y-%m")
        month_totals[key] = 0.0

    for p in payments:
        d = p.payment_date
        amount = float(p.amount or 0)
        if d:
            d_str = d.strftime("%Y-%m") if isinstance(d, date) else str(d)[:7]
            if d_str in month_totals:
                month_totals[d_str] += amount

    labels = []
    values = []
    for m_str, total in month_totals.items():
        try:
            dt = datetime.fromisoformat(m_str + "-01")
            labels.append(dt.strftime("%b %Y"))
        except ValueError:
            labels.append(m_str)
        values.append(round(total, 2))

    return labels, values


def generate_receipt_number():
    """Generate a unique receipt number: RCP-YYYYMMDD-XXXX."""
    now = datetime.now()
    seq = random.randint(1000, 9999)
    return f"RCP-{now.strftime('%Y%m%d')}-{seq}"


def get_member_name(member):
    """Return full name from a Member model object."""
    first = getattr(member, "first_name", "") or ""
    last = getattr(member, "last_name", "") or ""
    return f"{first} {last}".strip()


def get_trainer_name(trainer):
    """Return full name from a Trainer model object."""
    first = getattr(trainer, "first_name", "") or ""
    last = getattr(trainer, "last_name", "") or ""
    return f"{first} {last}".strip()


def get_status_badge(status):
    """Return Bootstrap badge class for a status string."""
    status_lower = (status or "").lower()
    mapping = {
        "active": "success", "inactive": "secondary", "on leave": "warning",
        "present": "success", "absent": "danger",
        "paid": "success", "pending": "warning", "overdue": "danger",
    }
    return mapping.get(status_lower, "primary")
