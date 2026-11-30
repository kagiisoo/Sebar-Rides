from datetime import datetime, timezone

from flask_login import UserMixin
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import check_password_hash, generate_password_hash

db = SQLAlchemy()

ROLES = ("rider", "driver", "admin")
RIDE_KINDS = ("shopping", "urgent")
RIDE_STATUSES = ("open", "accepted", "completed", "cancelled")


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    username = db.Column(db.String(40), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(10), nullable=False, default="rider")
    phone = db.Column(db.String(20), default="")  # made-up numbers only
    vehicle = db.Column(db.String(120), default="")  # drivers only
    plate = db.Column(db.String(20), default="")  # drivers only, number plate (made-up in demo)
    available = db.Column(db.Boolean, default=False)  # drivers: free right now?
    approved = db.Column(db.Boolean, default=True)  # drivers need admin approval

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def can_act(self):
        """Drivers may only act once an admin has approved them."""
        return self.role != "driver" or self.approved


class Ride(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    rider_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    driver_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    pickup = db.Column(db.String(120), nullable=False)
    destination = db.Column(db.String(120), nullable=False)
    when = db.Column(db.String(60), nullable=False)  # free text, e.g. "Friday 08:00"
    passengers = db.Column(db.Integer, default=1)
    kind = db.Column(db.String(10), default="shopping")
    note = db.Column(db.String(200), default="")
    price = db.Column(db.Integer)  # rand, set by the driver when accepting
    status = db.Column(db.String(10), default="open")
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    rider = db.relationship("User", foreign_keys=[rider_id])
    driver = db.relationship("User", foreign_keys=[driver_id])
