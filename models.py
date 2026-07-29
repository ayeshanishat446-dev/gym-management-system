"""
Gym Management System — Data Models (SQLAlchemy ORM)

All seven tables as SQLAlchemy models: Admin, MembershipPlan, Trainer,
Member, Attendance, Payment, Settings. Tables are created automatically
on first run via db.create_all().
"""

from datetime import datetime, date
from werkzeug.security import generate_password_hash, check_password_hash
from db import db


class Admin(db.Model):
    __tablename__ = "admin"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    full_name = db.Column(db.String(120))
    phone = db.Column(db.String(30))
    profile_image = db.Column(db.String(256))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @staticmethod
    def get_by_username(username):
        return Admin.query.filter_by(username=username).first()

    @staticmethod
    def get_by_id(admin_id):
        return db.session.get(Admin, admin_id)

    @staticmethod
    def update_profile(admin_id, data):
        admin = db.session.get(Admin, admin_id)
        if not admin:
            return None
        for key, value in data.items():
            setattr(admin, key, value)
        db.session.commit()
        return admin

    def to_dict(self):
        return {
            "id": self.id, "username": self.username, "email": self.email,
            "full_name": self.full_name, "phone": self.phone,
            "password_hash": self.password_hash,
        }


class MembershipPlan(db.Model):
    __tablename__ = "membership_plans"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(80), nullable=False)
    price = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    duration_months = db.Column(db.Integer, nullable=False, default=1)
    description = db.Column(db.Text)
    features = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    members = db.relationship("Member", backref="plan", foreign_keys="Member.membership_plan_id")

    @staticmethod
    def get_all():
        return MembershipPlan.query.order_by(MembershipPlan.price.asc()).all()

    @staticmethod
    def get_by_id(plan_id):
        return db.session.get(MembershipPlan, plan_id)

    @staticmethod
    def create(data):
        plan = MembershipPlan(**data)
        db.session.add(plan)
        db.session.commit()
        return plan

    @staticmethod
    def update(plan_id, data):
        plan = db.session.get(MembershipPlan, plan_id)
        if not plan:
            return None
        for key, value in data.items():
            setattr(plan, key, value)
        db.session.commit()
        return plan

    @staticmethod
    def delete(plan_id):
        plan = db.session.get(MembershipPlan, plan_id)
        if plan:
            db.session.delete(plan)
            db.session.commit()
        return True


class Trainer(db.Model):
    __tablename__ = "trainers"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    first_name = db.Column(db.String(80), nullable=False)
    last_name = db.Column(db.String(80), nullable=False)
    email = db.Column(db.String(120))
    phone = db.Column(db.String(30))
    gender = db.Column(db.String(20))
    specialization = db.Column(db.String(120))
    hire_date = db.Column(db.Date)
    salary = db.Column(db.Numeric(10, 2), default=0)
    status = db.Column(db.String(20), default="Active")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    assigned_members = db.relationship("Member", backref="trainer", foreign_keys="Member.trainer_id")

    @staticmethod
    def get_all(search=None, status=None, limit=None, offset=None, count=False):
        query = Trainer.query
        if search:
            pattern = f"%{search}%"
            query = query.filter(
                db.or_(
                    Trainer.first_name.ilike(pattern),
                    Trainer.last_name.ilike(pattern),
                    Trainer.email.ilike(pattern),
                    Trainer.specialization.ilike(pattern),
                )
            )
        if status and status != "all":
            query = query.filter(Trainer.status == status)
        query = query.order_by(Trainer.created_at.desc())
        if count:
            return query.count()
        if limit:
            query = query.limit(limit)
        if offset:
            query = query.offset(offset)
        return query.all()

    @staticmethod
    def get_by_id(trainer_id):
        return db.session.get(Trainer, trainer_id)

    @staticmethod
    def get_active():
        return Trainer.query.filter_by(status="Active").order_by(Trainer.first_name.asc()).all()

    @staticmethod
    def create(data):
        trainer = Trainer(**data)
        db.session.add(trainer)
        db.session.commit()
        return trainer

    @staticmethod
    def update(trainer_id, data):
        trainer = db.session.get(Trainer, trainer_id)
        if not trainer:
            return None
        for key, value in data.items():
            setattr(trainer, key, value)
        db.session.commit()
        return trainer

    @staticmethod
    def delete(trainer_id):
        trainer = db.session.get(Trainer, trainer_id)
        if trainer:
            db.session.delete(trainer)
            db.session.commit()
        return True

    def member_count(self):
        return Member.query.filter_by(trainer_id=self.id).count()


class Member(db.Model):
    __tablename__ = "members"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    first_name = db.Column(db.String(80), nullable=False)
    last_name = db.Column(db.String(80), nullable=False)
    email = db.Column(db.String(120))
    phone = db.Column(db.String(30))
    gender = db.Column(db.String(20))
    date_of_birth = db.Column(db.Date)
    address = db.Column(db.Text)
    membership_plan_id = db.Column(db.Integer, db.ForeignKey("membership_plans.id"))
    trainer_id = db.Column(db.Integer, db.ForeignKey("trainers.id"))
    join_date = db.Column(db.Date, default=date.today)
    status = db.Column(db.String(20), default="Active")
    emergency_contact = db.Column(db.String(120))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    @staticmethod
    def get_all(search=None, status=None, plan_id=None, trainer_id=None,
                limit=None, offset=None, count=False):
        query = Member.query
        if search:
            pattern = f"%{search}%"
            query = query.filter(
                db.or_(
                    Member.first_name.ilike(pattern),
                    Member.last_name.ilike(pattern),
                    Member.email.ilike(pattern),
                    Member.phone.ilike(pattern),
                )
            )
        if status and status != "all":
            query = query.filter(Member.status == status)
        if plan_id and plan_id != "all":
            query = query.filter(Member.membership_plan_id == int(plan_id))
        if trainer_id and trainer_id != "all":
            query = query.filter(Member.trainer_id == int(trainer_id))
        query = query.order_by(Member.created_at.desc())
        if count:
            return query.count()
        if limit:
            query = query.limit(limit)
        if offset:
            query = query.offset(offset)
        return query.all()

    @staticmethod
    def get_by_id(member_id):
        return db.session.get(Member, member_id)

    @staticmethod
    def create(data):
        member = Member(**data)
        db.session.add(member)
        db.session.commit()
        return member

    @staticmethod
    def update(member_id, data):
        member = db.session.get(Member, member_id)
        if not member:
            return None
        for key, value in data.items():
            setattr(member, key, value)
        db.session.commit()
        return member

    @staticmethod
    def delete(member_id):
        member = db.session.get(Member, member_id)
        if member:
            db.session.delete(member)
            db.session.commit()
        return True

    @staticmethod
    def count_by_status(status=None):
        if status:
            return Member.query.filter_by(status=status).count()
        return Member.query.count()


class Attendance(db.Model):
    __tablename__ = "attendance"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    member_id = db.Column(db.Integer, db.ForeignKey("members.id"), nullable=False)
    attendance_date = db.Column(db.Date, default=date.today)
    check_in_time = db.Column(db.DateTime)
    check_out_time = db.Column(db.DateTime)
    status = db.Column(db.String(20), default="Present")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    member = db.relationship("Member", backref="attendance_records")

    @staticmethod
    def get_all(search=None, date=None, limit=None, offset=None, count=False):
        query = Attendance.query
        if date:
            query = query.filter(Attendance.attendance_date == date)
        query = query.order_by(Attendance.attendance_date.desc(), Attendance.check_in_time.desc())
        if count:
            return query.count()
        if limit:
            query = query.limit(limit)
        if offset:
            query = query.offset(offset)
        return query.all()

    @staticmethod
    def get_by_member(member_id, limit=None):
        query = Attendance.query.filter_by(member_id=member_id).order_by(
            Attendance.attendance_date.desc()
        )
        if limit:
            query = query.limit(limit)
        return query.all()

    @staticmethod
    def get_today():
        return Attendance.query.filter_by(attendance_date=date.today()).order_by(
            Attendance.check_in_time.desc()
        ).all()

    @staticmethod
    def create(data):
        record = Attendance(**data)
        db.session.add(record)
        db.session.commit()
        return record

    @staticmethod
    def update(attendance_id, data):
        record = db.session.get(Attendance, attendance_id)
        if not record:
            return None
        for key, value in data.items():
            setattr(record, key, value)
        db.session.commit()
        return record

    @staticmethod
    def delete(attendance_id):
        record = db.session.get(Attendance, attendance_id)
        if record:
            db.session.delete(record)
            db.session.commit()
        return True

    @staticmethod
    def count_today():
        return Attendance.query.filter_by(attendance_date=date.today()).count()


class Payment(db.Model):
    __tablename__ = "payments"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    member_id = db.Column(db.Integer, db.ForeignKey("members.id"), nullable=False)
    membership_plan_id = db.Column(db.Integer, db.ForeignKey("membership_plans.id"))
    amount = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    payment_date = db.Column(db.Date, default=date.today)
    payment_method = db.Column(db.String(30), default="Cash")
    payment_status = db.Column(db.String(20), default="Paid")
    receipt_number = db.Column(db.String(50), unique=True)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    member = db.relationship("Member", backref="payment_records")
    plan = db.relationship("MembershipPlan", backref="payments")

    @staticmethod
    def get_all(search=None, status=None, limit=None, offset=None, count=False):
        query = Payment.query
        if search:
            pattern = f"%{search}%"
            query = query.filter(
                db.or_(
                    Payment.receipt_number.ilike(pattern),
                    Payment.notes.ilike(pattern),
                )
            )
        if status and status != "all":
            query = query.filter(Payment.payment_status == status)
        query = query.order_by(Payment.payment_date.desc())
        if count:
            return query.count()
        if limit:
            query = query.limit(limit)
        if offset:
            query = query.offset(offset)
        return query.all()

    @staticmethod
    def get_by_id(payment_id):
        return db.session.get(Payment, payment_id)

    @staticmethod
    def get_by_member(member_id):
        return Payment.query.filter_by(member_id=member_id).order_by(
            Payment.payment_date.desc()
        ).all()

    @staticmethod
    def create(data):
        payment = Payment(**data)
        db.session.add(payment)
        db.session.commit()
        return payment

    @staticmethod
    def update(payment_id, data):
        payment = db.session.get(Payment, payment_id)
        if not payment:
            return None
        for key, value in data.items():
            setattr(payment, key, value)
        db.session.commit()
        return payment

    @staticmethod
    def delete(payment_id):
        payment = db.session.get(Payment, payment_id)
        if payment:
            db.session.delete(payment)
            db.session.commit()
        return True

    @staticmethod
    def get_total_revenue():
        total = db.session.query(db.func.sum(Payment.amount)).filter_by(payment_status="Paid").scalar()
        return float(total) if total else 0.0

    @staticmethod
    def get_monthly_revenue():
        payments = Payment.query.filter_by(payment_status="Paid").all()
        monthly = {}
        for p in payments:
            if p.payment_date:
                month = p.payment_date.strftime("%Y-%m")
                monthly[month] = monthly.get(month, 0) + float(p.amount)
        return monthly


class Settings(db.Model):
    __tablename__ = "settings"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    gym_name = db.Column(db.String(120), default="PowerHouse Gym")
    logo_url = db.Column(db.String(256))
    address = db.Column(db.Text)
    phone = db.Column(db.String(30))
    email = db.Column(db.String(120))
    currency = db.Column(db.String(5), default="$")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    @staticmethod
    def get():
        return Settings.query.first()

    @staticmethod
    def update(settings_id, data):
        settings = db.session.get(Settings, settings_id)
        if not settings:
            return None
        for key, value in data.items():
            setattr(settings, key, value)
        db.session.commit()
        return settings
