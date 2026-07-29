"""
Gym Management System — Database Seeding

Creates sample data on first run only. If the admin table already has
records, seeding is skipped (idempotent). Seeds:
  - 1 admin (admin / admin123)
  - 3 membership plans (Basic, Premium, VIP)
  - 5 trainers
  - 12 members
  - attendance records (last 7 days)
  - payment records (one per member)
  - 1 settings row
"""

from datetime import datetime, date, timedelta
import random
from db import db
from models import (Admin, MembershipPlan, Trainer, Member, Attendance,
                     Payment, Settings)
from utils import generate_receipt_number


def seed_database():
    """Seed the database with sample data if it's empty."""
    if Admin.query.first() is not None:
        return

    # ===== Admin =====
    admin = Admin(
        username="admin",
        email="admin@powerhousegym.com",
        full_name="System Administrator",
        phone="+1-555-0100",
    )
    admin.set_password("admin123")
    db.session.add(admin)

    # ===== Membership Plans =====
    basic = MembershipPlan(
        name="Basic", price=29.99, duration_months=1,
        description="Entry-level plan with gym floor access",
        features="Gym floor access; Locker room; 1 trainer consultation",
    )
    premium = MembershipPlan(
        name="Premium", price=59.99, duration_months=3,
        description="Most popular plan with classes and tracking",
        features="All Basic features; Group classes; Fitness assessment; "
                 "2 PT sessions/month; Sauna access",
    )
    vip = MembershipPlan(
        name="VIP", price=119.99, duration_months=6,
        description="All-inclusive plan with personal training",
        features="All Premium features; Unlimited personal training; "
                "Nutrition plan; Priority booking; Massage therapy; Guest passes",
    )
    db.session.add_all([basic, premium, vip])
    db.session.flush()

    # ===== Trainers =====
    trainers_data = [
        ("Michael", "Stevens", "m.stevens@powerhousegym.com", "+1-555-0201",
         "Male", "Strength & Conditioning", date(2021, 3, 15), 4500, "Active"),
        ("Sarah", "Johnson", "s.johnson@powerhousegym.com", "+1-555-0202",
         "Female", "Yoga & Pilates", date(2020, 7, 1), 4200, "Active"),
        ("David", "Chen", "d.chen@powerhousegym.com", "+1-555-0203",
         "Male", "CrossFit & HIIT", date(2022, 1, 10), 4800, "Active"),
        ("Emily", "Rodriguez", "e.rodriguez@powerhousegym.com", "+1-555-0204",
         "Female", "Cardio & Spin", date(2021, 9, 20), 4000, "Active"),
        ("James", "Wilson", "j.wilson@powerhousegym.com", "+1-555-0205",
         "Male", "Nutrition & Wellness", date(2023, 2, 1), 3800, "On Leave"),
    ]
    trainer_objs = []
    for fn, ln, em, ph, gd, sp, hd, sal, st in trainers_data:
        t = Trainer(first_name=fn, last_name=ln, email=em, phone=ph,
                    gender=gd, specialization=sp, hire_date=hd,
                    salary=sal, status=st)
        trainer_objs.append(t)
        db.session.add(t)
    db.session.flush()

    # ===== Members (12) =====
    members_data = [
        ("John", "Anderson", "john.a@email.com", "+1-555-1001", "Male",
         date(1990, 5, 12), "123 Oak St, Springfield", 2, 0, -180, "Active", "Jane Anderson +1-555-9001"),
        ("Lisa", "Martinez", "lisa.m@email.com", "+1-555-1002", "Female",
         date(1995, 8, 23), "456 Elm Ave, Riverside", 1, 1, -120, "Active", "Carlos Martinez +1-555-9002"),
        ("Robert", "Taylor", "robert.t@email.com", "+1-555-1003", "Male",
         date(1988, 11, 30), "789 Pine Rd, Hill Valley", 0, 2, -60, "Active", "Mary Taylor +1-555-9003"),
        ("Jennifer", "Davis", "jennifer.d@email.com", "+1-555-1004", "Female",
         date(1992, 3, 15), "321 Maple Dr, Lakeside", 1, 3, -90, "Active", "Tom Davis +1-555-9004"),
        ("William", "Brown", "william.b@email.com", "+1-555-1005", "Male",
         date(1985, 7, 4), "654 Cedar Ln, Fairview", 2, 0, -200, "Active", "Sally Brown +1-555-9005"),
        ("Patricia", "Garcia", "patricia.g@email.com", "+1-555-1006", "Female",
         date(1993, 12, 18), "987 Birch St, Georgetown", 0, 1, -30, "Active", "Luis Garcia +1-555-9006"),
        ("Thomas", "Lee", "thomas.l@email.com", "+1-555-1007", "Male",
         date(1991, 9, 22), "147 Walnut Way, Centerville", 1, 2, -75, "Active", "Nancy Lee +1-555-9007"),
        ("Barbara", "Wilson", "barbara.w@email.com", "+1-555-1008", "Female",
         date(1987, 4, 9), "258 Spruce Ct, Madison", 2, 3, -150, "Active", "Bob Wilson +1-555-9008"),
        ("Charles", "Moore", "charles.m@email.com", "+1-555-1009", "Male",
         date(1994, 2, 28), "369 Aspen Pl, Shelbyville", 0, 4, -15, "Active", "Diana Moore +1-555-9009"),
        ("Susan", "Jackson", "susan.j@email.com", "+1-555-1010", "Female",
         date(1996, 6, 14), "741 Willow Blvd, Capital", 1, 0, -45, "Inactive", "Mark Jackson +1-555-9010"),
        ("Joseph", "White", "joseph.w@email.com", "+1-555-1011", "Male",
         date(1989, 10, 5), "852 Poplar St, Springfield", 2, 2, -210, "Active", "Rachel White +1-555-9011"),
        ("Jessica", "Thompson", "jessica.t@email.com", "+1-555-1012", "Female",
         date(1997, 1, 19), "963 Redwood Ave, Riverton", 0, 3, -10, "Active", "Kevin Thompson +1-555-9012"),
    ]
    plans = [basic, premium, vip]
    member_objs = []
    for fn, ln, em, ph, gd, dob, addr, pi, ti, jd_off, st, ec in members_data:
        m = Member(
            first_name=fn, last_name=ln, email=em, phone=ph, gender=gd,
            date_of_birth=dob, address=addr,
            membership_plan_id=plans[pi].id,
            trainer_id=trainer_objs[ti].id,
            join_date=date.today() + timedelta(days=jd_off),
            status=st, emergency_contact=ec,
        )
        member_objs.append(m)
        db.session.add(m)
    db.session.flush()

    # ===== Attendance (last 7 days, random for active members) =====
    for m in member_objs:
        if m.status != "Active":
            continue
        for d_off in range(7):
            if random.random() > 0.3:
                att_date = date.today() - timedelta(days=d_off)
                check_in = datetime.combine(att_date,
                    datetime.min.time().replace(hour=6 + random.randint(0, 3),
                                                minute=random.randint(0, 59)))
                check_out = datetime.combine(att_date,
                    datetime.min.time().replace(hour=8 + random.randint(0, 2),
                                                minute=random.randint(0, 59)))
                att = Attendance(
                    member_id=m.id, attendance_date=att_date,
                    check_in_time=check_in, check_out_time=check_out,
                    status="Present",
                )
                db.session.add(att)

    # ===== Payments (one per member) =====
    for idx, m in enumerate(member_objs, 1):
        plan = plans[0]
        if m.membership_plan_id == basic.id:
            plan = basic
        elif m.membership_plan_id == premium.id:
            plan = premium
        elif m.membership_plan_id == vip.id:
            plan = vip
        p = Payment(
            member_id=m.id, membership_plan_id=plan.id,
            amount=plan.price,
            payment_date=date.today() - timedelta(days=random.randint(0, 30)),
            payment_method=random.choice(["Cash", "Card", "Online"]),
            payment_status="Paid",
            receipt_number=generate_receipt_number(),
            notes="Monthly membership fee",
        )
        db.session.add(p)

    # ===== Settings =====
    settings = Settings(
        gym_name="PowerHouse Gym",
        address="100 Fitness Plaza, Downtown, NY 10001",
        phone="+1-555-0100",
        email="info@powerhousegym.com",
        currency="$",
    )
    db.session.add(settings)

    db.session.commit()
    print("  [Seed] Sample data created: 1 admin, 3 plans, 5 trainers, "
          "12 members, attendance + payments, 1 settings row.")
