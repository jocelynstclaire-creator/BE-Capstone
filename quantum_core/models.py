from datetime import datetime, timezone
from .extensions import db

VALID_ROLES = ("researcher", "lab_lead", "admin")

class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(
        db.String(30),
        nullable=False,
        default="researcher",
        server_default="researcher",
    )
    created_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )