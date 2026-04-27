"""
SQLAlchemy ORM models for the Crowd Management System.
"""
from datetime import datetime
from .extensions import db


class User(db.Model):
    __tablename__ = "users"

    id         = db.Column(db.Integer,      primary_key=True, autoincrement=True)
    name       = db.Column(db.String(120),  nullable=False)
    email      = db.Column(db.String(180),  unique=True)
    qr_code    = db.Column(db.String(64),   unique=True, nullable=False)
    is_valid   = db.Column(db.Boolean,      nullable=False, default=True)
    created_at = db.Column(db.DateTime,     nullable=False, default=datetime.utcnow)

    entries    = db.relationship("Entry", back_populates="user", lazy="dynamic")

    def to_dict(self):
        return {
            "id":       self.id,
            "name":     self.name,
            "email":    self.email,
            "qr_code":  self.qr_code,
            "is_valid": self.is_valid,
        }


class Entry(db.Model):
    __tablename__ = "entries"

    id         = db.Column(db.Integer,      primary_key=True, autoincrement=True)
    user_id    = db.Column(db.Integer,      db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    gate_id    = db.Column(db.String(32),   nullable=False, default="GATE-A")
    entry_time = db.Column(db.DateTime,     nullable=False, default=datetime.utcnow)
    exit_time  = db.Column(db.DateTime,     nullable=True)

    user       = db.relationship("User", back_populates="entries")

    def to_dict(self):
        return {
            "id":         self.id,
            "user_id":    self.user_id,
            "user_name":  self.user.name if self.user else None,
            "gate_id":    self.gate_id,
            "entry_time": self.entry_time.isoformat() if self.entry_time else None,
            "exit_time":  self.exit_time.isoformat()  if self.exit_time  else None,
        }


class CrowdData(db.Model):
    __tablename__ = "crowd_data"

    id        = db.Column(db.Integer,   primary_key=True, autoincrement=True)
    zone      = db.Column(db.String(32),nullable=False)
    count     = db.Column(db.Integer,   nullable=False, default=0)
    timestamp = db.Column(db.DateTime,  nullable=False, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id":        self.id,
            "zone":      self.zone,
            "count":     self.count,
            "timestamp": self.timestamp.isoformat(),
        }


class Alert(db.Model):
    __tablename__ = "alerts"

    TYPES = ("overcrowd", "fraud", "emergency", "camera_fail")

    id        = db.Column(db.Integer,   primary_key=True, autoincrement=True)
    type      = db.Column(db.Enum(*TYPES), nullable=False)
    message   = db.Column(db.Text,      nullable=False)
    zone      = db.Column(db.String(32),nullable=True)
    resolved  = db.Column(db.Boolean,   nullable=False, default=False)
    timestamp = db.Column(db.DateTime,  nullable=False, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id":        self.id,
            "type":      self.type,
            "message":   self.message,
            "zone":      self.zone,
            "resolved":  self.resolved,
            "timestamp": self.timestamp.isoformat(),
        }
