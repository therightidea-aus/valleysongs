from datetime import datetime, timezone
from uuid import uuid4

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from . import db


def utcnow():
    return datetime.now(timezone.utc)


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Song(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255), nullable=False, index=True)
    lyrics = db.Column(db.Text, nullable=False, default="")
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = db.Column(
        db.DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )


class SongSet(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), nullable=False)
    slug = db.Column(db.String(64), unique=True, nullable=False, index=True)
    service_date = db.Column(db.Date, nullable=True)
    archived = db.Column(db.Boolean, default=False, nullable=False, index=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = db.Column(
        db.DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )
    entries = db.relationship(
        "SetSong",
        back_populates="song_set",
        cascade="all, delete-orphan",
        order_by="SetSong.position",
    )

    @staticmethod
    def new_slug():
        return uuid4().hex[:12]


class SetSong(db.Model):
    __table_args__ = (
        db.UniqueConstraint("song_set_id", "position", name="uq_set_position"),
    )
    id = db.Column(db.Integer, primary_key=True)
    song_set_id = db.Column(
        db.Integer, db.ForeignKey("song_set.id", ondelete="CASCADE"), nullable=False
    )
    song_id = db.Column(
        db.Integer, db.ForeignKey("song.id", ondelete="RESTRICT"), nullable=False
    )
    position = db.Column(db.Integer, nullable=False)
    song_set = db.relationship("SongSet", back_populates="entries")
    song = db.relationship("Song")

