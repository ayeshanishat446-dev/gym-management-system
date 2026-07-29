"""
Gym Management System — Route Definitions

All application routes: authentication, dashboard, members, trainers,
membership plans, attendance, payments, reports, profile, settings, and
the ZIP download endpoint. Uses Flask-SQLAlchemy ORM queries.
"""

from flask import (render_template, request, redirect, url_for, flash,
                   session, send_file)
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, date, timedelta
import io
import zipfile
import os

from auth import login_required
from db import db
from models import (Admin, Member, Trainer, MembershipPlan, Attendance,
                    Payment, Settings)
from utils import (format_currency, format_date, get_pagination_meta,
                   get_attendance_chart_data, get_revenue_chart_data,
                   generate_receipt_number, get_member_name,
                   get_trainer_name, get_status_badge)
from config import Config


def register_routes(app):

    # ===== Context processor — inject global template variables =====
    @app.context_processor
    def inject_globals():
        settings = Settings.get()
        admin = None
        if "admin_id" in session:
            admin = Admin.get_by_id(session["admin_id"])
        return {
            "settings": settings,
            "current_admin": admin,
            "currency": (settings.currency if settings else "$"),
        }

    # ===== Jinja filters and globals =====
    app.jinja_env.globals["min"] = min
    app.jinja_env.globals["max"] = max

    @app.template_filter("fmt_currency")
    def _fmt_currency(amount):
        settings = Settings.get()
        return format_currency(amount, settings.currency if settings else "$")

    @app.template_filter("fmt_date")
    def _fmt_date(date_val, fmt="%b %d, %Y"):
        return format_date(date_val, fmt)

    # ===== Error handlers =====
    @app.errorhandler(404)
    def page_not_found(e):
        return render_template("error.html", code=404,
                               message="Page not found"), 404

    @app.errorhandler(500)
    def internal_error(e):
        return render_template("error.html", code=500,
                               message="Internal server error"), 500

    # ===== AUTH ROUTES =====

    @app.route("/")
    @app.route("/login", methods=["GET", "POST"])
    def login():
        if "admin_id" in session:
            return redirect(url_for("dashboard"))

        if request.method == "POST":
            username = request.form.get("username", "").strip()
            password = request.form.get("password", "")

            if not username or not password:
                flash("Please enter both username and password.", "error")
                return render_template("login.html")

            admin = Admin.get_by_username(username)

            if admin and admin.check_password(password):
                session["admin_id"] = admin.id
                session["admin_username"] = admin.username
                flash(f"Welcome back, {admin.full_name or admin.username}!", "success")
                return redirect(url_for("dashboard"))
            else:
                flash("Invalid username or password.", "error")
                return render_template("login.html")

        return render_template("login.html")

    @app.route("/logout")
    def logout():
        session.clear()
        flash("You have been logged out successfully.", "success")
        return redirect(url_for("login"))

    # ===== DASHBOARD =====

    @app.route("/dashboard")
    @login_required
    def dashboard():
        total_members = Member.count_by_status()
        total_trainers = len(Trainer.get_active())
        total_revenue = Payment.get_total_revenue()
        attendance_today = Attendance.count_today()

        # Recent members (last 5)
        recent_members = Member.get_all(limit=5)

        # Today's attendance
        today_attendance = Attendance.get_today()
        today_member_names = {}
        for r in today_attendance:
            if r.member_id not in today_member_names:
                m = Member.get_by_id(r.member_id)
                today_member_names[r.member_id] = get_member_name(m) if m else "Unknown"

        # Chart data
        all_attendance = Attendance.get_all(limit=500)
        att_labels, att_values = get_attendance_chart_data(all_attendance, days=7)

        all_payments = Payment.get_all(limit=500)
        rev_labels, rev_values = get_revenue_chart_data(all_payments, months=6)

        # Plan distribution
        plans = MembershipPlan.get_all()
        plan_dist_labels = [p.name for p in plans]
        plan_dist_values = [Member.get_all(plan_id=p.id, count=True) for p in plans]

        return render_template("dashboard.html",
                               total_members=total_members,
                               total_trainers=total_trainers,
                               total_revenue=total_revenue,
                               attendance_today=attendance_today,
                               recent_members=recent_members,
                               today_attendance=today_attendance,
                               today_member_names=today_member_names,
                               att_labels=att_labels,
                               att_values=att_values,
                               rev_labels=rev_labels,
                               rev_values=rev_values,
                               plan_dist_labels=plan_dist_labels,
                               plan_dist_values=plan_dist_values)

    # ===== MEMBERS =====

    @app.route("/members")
    @login_required
    def members():
        page = request.args.get("page", 1, type=int)
        per_page = Config.MEMBERS_PER_PAGE
        search = request.args.get("search", "").strip()
        status = request.args.get("status", "all")
        plan_id = request.args.get("plan", "all")
        trainer_id = request.args.get("trainer", "all")

        total = Member.get_all(search=search or None, status=status,
                               plan_id=plan_id, trainer_id=trainer_id,
                               count=True)
        offset = (page - 1) * per_page
        members_list = Member.get_all(search=search or None, status=status,
                                       plan_id=plan_id, trainer_id=trainer_id,
                                       limit=per_page, offset=offset)

        pagination = get_pagination_meta(total, page, per_page)
        all_plans = MembershipPlan.get_all()
        all_trainers = Trainer.get_all()

        return render_template("members.html",
                               members=members_list,
                               pagination=pagination,
                               search=search,
                               status=status,
                               plan_id=plan_id,
                               trainer_id=trainer_id,
                               plans=all_plans,
                               trainers=all_trainers)

    @app.route("/members/add", methods=["GET", "POST"])
    @login_required
    def add_member():
        if request.method == "POST":
            data = {
                "first_name": request.form.get("first_name", "").strip(),
                "last_name": request.form.get("last_name", "").strip(),
                "email": request.form.get("email", "").strip() or None,
                "phone": request.form.get("phone", "").strip() or None,
                "gender": request.form.get("gender", "").strip() or None,
                "date_of_birth": _parse_date(request.form.get("date_of_birth")),
                "address": request.form.get("address", "").strip() or None,
                "membership_plan_id": int(request.form.get("membership_plan_id")) if request.form.get("membership_plan_id") else None,
                "trainer_id": int(request.form.get("trainer_id")) if request.form.get("trainer_id") else None,
                "join_date": _parse_date(request.form.get("join_date")) or date.today(),
                "status": request.form.get("status", "Active"),
                "emergency_contact": request.form.get("emergency_contact", "").strip() or None,
            }

            if not data["first_name"] or not data["last_name"]:
                flash("First name and last name are required.", "error")
                plans = MembershipPlan.get_all()
                trainers = Trainer.get_active()
                return render_template("member_form.html", member=None,
                                       plans=plans, trainers=trainers)

            Member.create(data)
            flash(f"Member {data['first_name']} {data['last_name']} added successfully!", "success")
            return redirect(url_for("members"))

        plans = MembershipPlan.get_all()
        trainers = Trainer.get_active()
        return render_template("member_form.html", member=None,
                               plans=plans, trainers=trainers)

    @app.route("/members/<member_id>/edit", methods=["GET", "POST"])
    @login_required
    def edit_member(member_id):
        member = Member.get_by_id(member_id)
        if not member:
            flash("Member not found.", "error")
            return redirect(url_for("members"))

        if request.method == "POST":
            data = {
                "first_name": request.form.get("first_name", "").strip(),
                "last_name": request.form.get("last_name", "").strip(),
                "email": request.form.get("email", "").strip() or None,
                "phone": request.form.get("phone", "").strip() or None,
                "gender": request.form.get("gender", "").strip() or None,
                "date_of_birth": _parse_date(request.form.get("date_of_birth")),
                "address": request.form.get("address", "").strip() or None,
                "membership_plan_id": int(request.form.get("membership_plan_id")) if request.form.get("membership_plan_id") else None,
                "trainer_id": int(request.form.get("trainer_id")) if request.form.get("trainer_id") else None,
                "join_date": _parse_date(request.form.get("join_date")) or member.join_date,
                "status": request.form.get("status", "Active"),
                "emergency_contact": request.form.get("emergency_contact", "").strip() or None,
            }

            if not data["first_name"] or not data["last_name"]:
                flash("First name and last name are required.", "error")
                plans = MembershipPlan.get_all()
                trainers = Trainer.get_active()
                return render_template("member_form.html", member=member,
                                       plans=plans, trainers=trainers)

            Member.update(member_id, data)
            flash("Member updated successfully!", "success")
            return redirect(url_for("members"))

        plans = MembershipPlan.get_all()
        trainers = Trainer.get_active()
        return render_template("member_form.html", member=member,
                               plans=plans, trainers=trainers)

    @app.route("/members/<member_id>/view")
    @login_required
    def view_member(member_id):
        member = Member.get_by_id(member_id)
        if not member:
            flash("Member not found.", "error")
            return redirect(url_for("members"))

        member_attendance = Attendance.get_by_member(member_id, limit=10)
        member_payments = Payment.get_by_member(member_id)

        return render_template("member_view.html",
                               member=member,
                               attendance=member_attendance,
                               payments=member_payments)

    @app.route("/members/<member_id>/delete", methods=["POST"])
    @login_required
    def delete_member(member_id):
        member = Member.get_by_id(member_id)
        if not member:
            flash("Member not found.", "error")
            return redirect(url_for("members"))

        name = get_member_name(member)
        Member.delete(member_id)
        flash(f"Member {name} deleted successfully.", "success")
        return redirect(url_for("members"))

    # ===== TRAINERS =====

    @app.route("/trainers")
    @login_required
    def trainers():
        page = request.args.get("page", 1, type=int)
        per_page = Config.TRAINERS_PER_PAGE
        search = request.args.get("search", "").strip()
        status = request.args.get("status", "all")

        total = Trainer.get_all(search=search or None, status=status, count=True)
        offset = (page - 1) * per_page
        trainers_list = Trainer.get_all(search=search or None, status=status,
                                        limit=per_page, offset=offset)

        pagination = get_pagination_meta(total, page, per_page)

        return render_template("trainers.html",
                               trainers=trainers_list,
                               pagination=pagination,
                               search=search,
                               status=status)

    @app.route("/trainers/add", methods=["GET", "POST"])
    @login_required
    def add_trainer():
        if request.method == "POST":
            data = {
                "first_name": request.form.get("first_name", "").strip(),
                "last_name": request.form.get("last_name", "").strip(),
                "email": request.form.get("email", "").strip() or None,
                "phone": request.form.get("phone", "").strip() or None,
                "gender": request.form.get("gender", "").strip() or None,
                "specialization": request.form.get("specialization", "").strip() or None,
                "hire_date": _parse_date(request.form.get("hire_date")) or date.today(),
                "salary": float(request.form.get("salary", 0) or 0),
                "status": request.form.get("status", "Active"),
            }

            if not data["first_name"] or not data["last_name"]:
                flash("First name and last name are required.", "error")
                return render_template("trainer_form.html", trainer=None)

            Trainer.create(data)
            flash(f"Trainer {data['first_name']} {data['last_name']} added successfully!", "success")
            return redirect(url_for("trainers"))

        return render_template("trainer_form.html", trainer=None)

    @app.route("/trainers/<trainer_id>/edit", methods=["GET", "POST"])
    @login_required
    def edit_trainer(trainer_id):
        trainer = Trainer.get_by_id(trainer_id)
        if not trainer:
            flash("Trainer not found.", "error")
            return redirect(url_for("trainers"))

        if request.method == "POST":
            data = {
                "first_name": request.form.get("first_name", "").strip(),
                "last_name": request.form.get("last_name", "").strip(),
                "email": request.form.get("email", "").strip() or None,
                "phone": request.form.get("phone", "").strip() or None,
                "gender": request.form.get("gender", "").strip() or None,
                "specialization": request.form.get("specialization", "").strip() or None,
                "hire_date": _parse_date(request.form.get("hire_date")) or trainer.hire_date,
                "salary": float(request.form.get("salary", 0) or 0),
                "status": request.form.get("status", "Active"),
            }

            if not data["first_name"] or not data["last_name"]:
                flash("First name and last name are required.", "error")
                return render_template("trainer_form.html", trainer=trainer)

            Trainer.update(trainer_id, data)
            flash("Trainer updated successfully!", "success")
            return redirect(url_for("trainers"))

        return render_template("trainer_form.html", trainer=trainer)

    @app.route("/trainers/<trainer_id>/delete", methods=["POST"])
    @login_required
    def delete_trainer(trainer_id):
        trainer = Trainer.get_by_id(trainer_id)
        if not trainer:
            flash("Trainer not found.", "error")
            return redirect(url_for("trainers"))

        name = get_trainer_name(trainer)
        Trainer.delete(trainer_id)
        flash(f"Trainer {name} deleted successfully.", "success")
        return redirect(url_for("trainers"))

    # ===== MEMBERSHIP PLANS =====

    @app.route("/plans")
    @login_required
    def plans():
        plans_list = MembershipPlan.get_all()
        return render_template("plans.html", plans=plans_list)

    @app.route("/plans/add", methods=["GET", "POST"])
    @login_required
    def add_plan():
        if request.method == "POST":
            data = {
                "name": request.form.get("name", "").strip(),
                "price": float(request.form.get("price", 0) or 0),
                "duration_months": int(request.form.get("duration_months", 1) or 1),
                "description": request.form.get("description", "").strip() or None,
                "features": request.form.get("features", "").strip() or None,
            }

            if not data["name"]:
                flash("Plan name is required.", "error")
                return render_template("plan_form.html", plan=None)

            MembershipPlan.create(data)
            flash(f"Plan '{data['name']}' added successfully!", "success")
            return redirect(url_for("plans"))

        return render_template("plan_form.html", plan=None)

    @app.route("/plans/<plan_id>/edit", methods=["GET", "POST"])
    @login_required
    def edit_plan(plan_id):
        plan = MembershipPlan.get_by_id(plan_id)
        if not plan:
            flash("Plan not found.", "error")
            return redirect(url_for("plans"))

        if request.method == "POST":
            data = {
                "name": request.form.get("name", "").strip(),
                "price": float(request.form.get("price", 0) or 0),
                "duration_months": int(request.form.get("duration_months", 1) or 1),
                "description": request.form.get("description", "").strip() or None,
                "features": request.form.get("features", "").strip() or None,
            }

            if not data["name"]:
                flash("Plan name is required.", "error")
                return render_template("plan_form.html", plan=plan)

            MembershipPlan.update(plan_id, data)
            flash("Plan updated successfully!", "success")
            return redirect(url_for("plans"))

        return render_template("plan_form.html", plan=plan)

    @app.route("/plans/<plan_id>/delete", methods=["POST"])
    @login_required
    def delete_plan(plan_id):
        plan = MembershipPlan.get_by_id(plan_id)
        if not plan:
            flash("Plan not found.", "error")
            return redirect(url_for("plans"))

        name = plan.name
        MembershipPlan.delete(plan_id)
        flash(f"Plan '{name}' deleted successfully.", "success")
        return redirect(url_for("plans"))

    # ===== ATTENDANCE =====

    @app.route("/attendance")
    @login_required
    def attendance():
        page = request.args.get("page", 1, type=int)
        per_page = Config.ATTENDANCE_PER_PAGE
        search = request.args.get("search", "").strip()
        att_date = request.args.get("date", "")

        total = Attendance.get_all(count=True)
        offset = (page - 1) * per_page
        records = Attendance.get_all(limit=per_page, offset=offset)

        # Build member name cache
        member_cache = {}
        for r in records:
            if r.member_id not in member_cache:
                m = Member.get_by_id(r.member_id)
                member_cache[r.member_id] = get_member_name(m) if m else "Unknown"

        pagination = get_pagination_meta(total, page, per_page)

        # For the check-in form
        active_members = Member.get_all(status="Active")

        return render_template("attendance.html",
                               records=records,
                               pagination=pagination,
                               search=search,
                               att_date=att_date,
                               active_members=active_members,
                               member_cache=member_cache)

    @app.route("/attendance/checkin", methods=["POST"])
    @login_required
    def checkin():
        member_id = request.form.get("member_id", "").strip()
        att_date_str = request.form.get("attendance_date") or date.today().isoformat()
        status = request.form.get("status", "Present")

        if not member_id:
            flash("Please select a member.", "error")
            return redirect(url_for("attendance"))

        member = Member.get_by_id(member_id)
        if not member:
            flash("Member not found.", "error")
            return redirect(url_for("attendance"))

        att_date = _parse_date(att_date_str) or date.today()

        # Check if already checked in on this date
        existing = Attendance.get_by_member(member_id, limit=50)
        for r in existing:
            if r.attendance_date == att_date:
                flash(f"{get_member_name(member)} already checked in on {att_date.isoformat()}.", "warning")
                return redirect(url_for("attendance"))

        data = {
            "member_id": int(member_id),
            "attendance_date": att_date,
            "check_in_time": datetime.now(),
            "status": status,
        }
        Attendance.create(data)
        flash(f"Check-in recorded for {get_member_name(member)}.", "success")
        return redirect(url_for("attendance"))

    @app.route("/attendance/<attendance_id>/delete", methods=["POST"])
    @login_required
    def delete_attendance(attendance_id):
        Attendance.delete(attendance_id)
        flash("Attendance record deleted.", "success")
        return redirect(url_for("attendance"))

    # ===== PAYMENTS =====

    @app.route("/payments")
    @login_required
    def payments():
        page = request.args.get("page", 1, type=int)
        per_page = Config.PAYMENTS_PER_PAGE
        search = request.args.get("search", "").strip()
        status = request.args.get("status", "all")

        total = Payment.get_all(search=search or None, status=status, count=True)
        offset = (page - 1) * per_page
        payments_list = Payment.get_all(search=search or None, status=status,
                                        limit=per_page, offset=offset)

        # Build caches for member and plan names
        member_cache = {}
        plan_cache = {}
        for p in payments_list:
            if p.member_id and p.member_id not in member_cache:
                m = Member.get_by_id(p.member_id)
                member_cache[p.member_id] = get_member_name(m) if m else "Unknown"
            if p.membership_plan_id and p.membership_plan_id not in plan_cache:
                pl = MembershipPlan.get_by_id(p.membership_plan_id)
                plan_cache[p.membership_plan_id] = pl.name if pl else "N/A"

        pagination = get_pagination_meta(total, page, per_page)

        active_members = Member.get_all()
        all_plans = MembershipPlan.get_all()
        total_revenue = Payment.get_total_revenue()

        return render_template("payments.html",
                               payments=payments_list,
                               pagination=pagination,
                               search=search,
                               status=status,
                               active_members=active_members,
                               plans=all_plans,
                               total_revenue=total_revenue,
                               member_cache=member_cache,
                               plan_cache=plan_cache)

    @app.route("/payments/add", methods=["POST"])
    @login_required
    def add_payment():
        member_id = request.form.get("member_id", "").strip()
        amount = float(request.form.get("amount", 0) or 0)
        payment_date_str = request.form.get("payment_date") or date.today().isoformat()
        payment_method = request.form.get("payment_method", "Cash")
        payment_status = request.form.get("payment_status", "Paid")
        notes = request.form.get("notes", "").strip() or None

        if not member_id:
            flash("Please select a member.", "error")
            return redirect(url_for("payments"))

        member = Member.get_by_id(member_id)
        if not member:
            flash("Member not found.", "error")
            return redirect(url_for("payments"))

        data = {
            "member_id": int(member_id),
            "membership_plan_id": member.membership_plan_id,
            "amount": amount,
            "payment_date": _parse_date(payment_date_str) or date.today(),
            "payment_method": payment_method,
            "payment_status": payment_status,
            "receipt_number": generate_receipt_number(),
            "notes": notes,
        }
        Payment.create(data)
        flash(f"Payment of {format_currency(amount)} recorded for {get_member_name(member)}.", "success")
        return redirect(url_for("payments"))

    @app.route("/payments/<payment_id>/view")
    @login_required
    def view_payment(payment_id):
        payment = Payment.get_by_id(payment_id)
        if not payment:
            flash("Payment not found.", "error")
            return redirect(url_for("payments"))

        member = Member.get_by_id(payment.member_id) if payment.member_id else None
        plan = MembershipPlan.get_by_id(payment.membership_plan_id) if payment.membership_plan_id else None

        return render_template("payment_receipt.html",
                               payment=payment,
                               member=member,
                               plan=plan)

    @app.route("/payments/<payment_id>/delete", methods=["POST"])
    @login_required
    def delete_payment(payment_id):
        Payment.delete(payment_id)
        flash("Payment record deleted.", "success")
        return redirect(url_for("payments"))

    # ===== REPORTS =====

    @app.route("/reports")
    @login_required
    def reports():
        # Revenue by month (last 6 months)
        all_payments = Payment.get_all(limit=500)
        rev_labels, rev_values = get_revenue_chart_data(all_payments, months=6)

        # Attendance by day (last 7 days)
        all_attendance = Attendance.get_all(limit=500)
        att_labels, att_values = get_attendance_chart_data(all_attendance, days=7)

        # Plan distribution
        plans = MembershipPlan.get_all()
        plan_labels = [p.name for p in plans]
        plan_values = [Member.get_all(plan_id=p.id, count=True) for p in plans]

        # Summary stats
        total_revenue = Payment.get_total_revenue()
        total_members = Member.count_by_status()
        total_active = Member.count_by_status("Active")
        total_trainers = len(Trainer.get_active())
        total_attendance = Attendance.get_all(count=True)

        # Recent payments
        recent_payments = Payment.get_all(limit=10)
        member_cache = {}
        for p in recent_payments:
            if p.member_id and p.member_id not in member_cache:
                m = Member.get_by_id(p.member_id)
                member_cache[p.member_id] = get_member_name(m) if m else "Unknown"

        return render_template("reports.html",
                               rev_labels=rev_labels,
                               rev_values=rev_values,
                               att_labels=att_labels,
                               att_values=att_values,
                               plan_labels=plan_labels,
                               plan_values=plan_values,
                               total_revenue=total_revenue,
                               total_members=total_members,
                               total_active=total_active,
                               total_trainers=total_trainers,
                               total_attendance=total_attendance,
                               recent_payments=recent_payments,
                               member_cache=member_cache)

    # ===== PROFILE =====

    @app.route("/profile", methods=["GET", "POST"])
    @login_required
    def profile():
        admin = Admin.get_by_id(session["admin_id"])
        if not admin:
            flash("Admin account not found.", "error")
            return redirect(url_for("logout"))

        if request.method == "POST":
            full_name = request.form.get("full_name", "").strip()
            email = request.form.get("email", "").strip()
            phone = request.form.get("phone", "").strip()

            data = {"full_name": full_name, "email": email, "phone": phone}

            # Password change (optional)
            current_pw = request.form.get("current_password", "")
            new_pw = request.form.get("new_password", "")
            confirm_pw = request.form.get("confirm_password", "")

            if new_pw:
                if not current_pw:
                    flash("Current password is required to change password.", "error")
                    return render_template("profile.html", admin=admin)
                if not admin.check_password(current_pw):
                    flash("Current password is incorrect.", "error")
                    return render_template("profile.html", admin=admin)
                if new_pw != confirm_pw:
                    flash("New passwords do not match.", "error")
                    return render_template("profile.html", admin=admin)
                if len(new_pw) < 6:
                    flash("Password must be at least 6 characters.", "error")
                    return render_template("profile.html", admin=admin)
                data["password_hash"] = generate_password_hash(new_pw)

            Admin.update_profile(admin.id, data)
            flash("Profile updated successfully!", "success")
            return redirect(url_for("profile"))

        return render_template("profile.html", admin=admin)

    # ===== SETTINGS =====

    @app.route("/settings", methods=["GET", "POST"])
    @login_required
    def settings():
        settings = Settings.get()
        if not settings:
            flash("Settings not configured.", "error")
            return redirect(url_for("dashboard"))

        if request.method == "POST":
            data = {
                "gym_name": request.form.get("gym_name", "").strip(),
                "address": request.form.get("address", "").strip() or None,
                "phone": request.form.get("phone", "").strip() or None,
                "email": request.form.get("email", "").strip() or None,
                "currency": request.form.get("currency", "$").strip() or "$",
                "logo_url": request.form.get("logo_url", "").strip() or None,
            }
            Settings.update(settings.id, data)
            flash("Settings updated successfully!", "success")
            return redirect(url_for("settings"))

        return render_template("settings.html", settings=settings)

    # ===== DOWNLOAD ZIP =====

    @app.route("/download/project")
    @login_required
    def download_project():
        """Package all project files into a ZIP for download."""
        project_root = os.path.dirname(os.path.abspath(__file__))

        include_dirs = ["templates", "static"]
        include_files = [
            "app.py", "config.py", "db.py", "models.py", "routes.py",
            "auth.py", "utils.py", "seed.py", "requirements.txt", "README.md",
            ".env.example", ".gitignore",
        ]

        buf = io.BytesIO()
        zf = zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED)

        for fname in include_files:
            fpath = os.path.join(project_root, fname)
            if os.path.isfile(fpath):
                zf.write(fpath, arcname=f"gym_management_system/{fname}")

        for d in include_dirs:
            dpath = os.path.join(project_root, d)
            if not os.path.isdir(dpath):
                continue
            for root, dirs, files in os.walk(dpath):
                for f in files:
                    full = os.path.join(root, f)
                    rel = os.path.relpath(full, project_root)
                    zf.write(full, arcname=f"gym_management_system/{rel}")

        zf.close()
        buf.seek(0)

        return send_file(
            buf,
            mimetype="application/zip",
            as_attachment=True,
            download_name="gym_management_system.zip"
        )


def _parse_date(date_str):
    """Parse an ISO date string (YYYY-MM-DD) into a date object, or None."""
    if not date_str:
        return None
    try:
        return datetime.strptime(date_str, "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return None
