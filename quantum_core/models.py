from datetime import datetime, timezone
from .extensions import db

VALID_ROLES = ("researcher", "lab_lead", "admin")
VALID_EXPERIMENT_STATUSES = ("queued", "running", "completed", "failed")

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

    experiments = db.relationship("Experiment", back_populates="user", lazy=True)

class Experiment(db.Model):
    __tablename__ = "experiments"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    name = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text, nullable=True)
    backend = db.Column(db.String(80), nullable=False)
    shots = db.Column(db.Integer, nullable=False, default=1024, server_default="1024")
    circuit_depth = db.Column(db.Integer, nullable=True)
    status = db.Column(db.String(20), nullable=False, default="queued", server_default="queued")
    results_json = db.Column(db.Text, nullable=True)
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    user = db.relationship("User", back_populates="experiments")

    def __repr__(self) -> str:
        return f"<Experiment id={self.id} name={self.name!r} status={self.status!r} user_id={self.user_id}>"