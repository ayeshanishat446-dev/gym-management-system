# Gym Management System

A complete Gym Management System built with Flask and SQLite. Manage gym
members, trainers, membership plans, attendance, payments, and generate
reports — all from a modern, responsive admin dashboard.

No API keys, cloud database, or environment variables required. The SQLite
database is created automatically on first run.

## Features

- **Admin Login & Logout** — Session-based authentication
- **Dashboard** — Statistics cards, attendance & revenue charts, plan distribution
- **Member Management** — Add, edit, delete, search, view with pagination
- **Trainer Management** — Add, edit, delete, search with pagination
- **Membership Plans** — Basic, Premium, VIP tiers with pricing
- **Attendance** — Daily check-in with history
- **Payments** — Fee tracking, payment history, printable receipts
- **Reports** — Revenue, attendance, and member statistics with charts
- **Admin Profile** — Update name, email, phone, and password
- **Settings** — Gym name, logo, contact details, currency
- **Responsive Design** — Works on desktop and mobile
- **Downloadable ZIP** — Download the complete project from the Settings page

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | HTML5, CSS3, Bootstrap 5, JavaScript, Chart.js, Font Awesome |
| Backend | Python Flask |
| Database | SQLite (via Flask-SQLAlchemy) |

## Default Login

```
Username: admin
Password: admin123
```

## Installation & Running

1. **Install Python dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Run the application:**
   ```bash
   python app.py
   ```

3. **Open in browser:**
   Navigate to `http://localhost:5000`

That's it. The SQLite database (`gym.db`) is created automatically in the
project directory on first run, with all tables and sample data seeded.

## Database Schema

| Table | Description |
|-------|-------------|
| `admin` | Admin accounts for dashboard login |
| `members` | Gym member records |
| `trainers` | Trainer/staff records |
| `membership_plans` | Membership tiers (Basic, Premium, VIP) |
| `attendance` | Daily check-in/check-out records |
| `payments` | Payment transactions and receipts |
| `settings` | Gym configuration (name, logo, contact) |

## Sample Data

On first run, the database is seeded with:
- 1 admin account (admin / admin123)
- 3 membership plans (Basic $29.99, Premium $59.99, VIP $119.99)
- 5 trainers with varied specializations
- 12 members across different plans and trainers
- Attendance records for the past 7 days
- 12 payment records (one per member)
- 1 settings row (gym configuration)

## Project Structure

```
gym_management_system/
├── app.py              # Application entry point
├── config.py           # Configuration
├── db.py               # SQLAlchemy database instance
├── models.py           # ORM models (Admin, Member, Trainer, etc.)
├── routes.py           # All Flask route definitions
├── auth.py             # Login decorator
├── utils.py            # Helper functions
├── seed.py             # Database seeding on first run
├── requirements.txt    # Python dependencies
├── .env.example        # Optional environment variables
├── README.md           # This file
├── gym.db              # SQLite database (auto-created)
├── templates/          # HTML templates (Jinja2)
│   ├── base.html
│   ├── login.html
│   ├── dashboard.html
│   ├── members.html
│   ├── member_form.html
│   ├── member_view.html
│   ├── trainers.html
│   ├── trainer_form.html
│   ├── plans.html
│   ├── plan_form.html
│   ├── attendance.html
│   ├── payments.html
│   ├── payment_receipt.html
│   ├── reports.html
│   ├── profile.html
│   ├── settings.html
│   └── error.html
└── static/
    ├── css/
    │   └── style.css   # Custom gym theme styles
    ├── js/
    │   └── app.js     # Client-side JavaScript
    └── images/        # Logo and image assets
```

## License

This project is intended for educational use as an engineering mini-project.
