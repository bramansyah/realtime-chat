from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import random
from config import Config

db = SQLAlchemy()


class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(30), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    display_name = db.Column(db.String(50))
    avatar_color = db.Column(db.String(7), default='#4ECDC4')
    bio = db.Column(db.String(200), default='')
    is_online = db.Column(db.Boolean, default=False)
    last_seen = db.Column(db.DateTime, default=datetime.utcnow)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    messages = db.relationship('Message', backref='author', lazy='dynamic')
    owned_rooms = db.relationship('Room', backref='owner', lazy='dynamic')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def initials(self):
        name = self.display_name or self.username
        parts = name.split()
        if len(parts) >= 2:
            return (parts[0][0] + parts[1][0]).upper()
        return name[:2].upper()

    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'display_name': self.display_name or self.username,
            'avatar_color': self.avatar_color,
            'initials': self.initials,
            'is_online': self.is_online,
            'last_seen': self.last_seen.strftime('%Y-%m-%d %H:%M:%S') if self.last_seen else None,
            'bio': self.bio
        }

    @staticmethod
    def random_color():
        return random.choice(Config.AVATAR_COLORS)


# Tabel many-to-many untuk room members
room_members = db.Table('room_members',
    db.Column('user_id', db.Integer, db.ForeignKey('users.id'), primary_key=True),
    db.Column('room_id', db.Integer, db.ForeignKey('rooms.id'), primary_key=True),
    db.Column('joined_at', db.DateTime, default=datetime.utcnow)
)


class Room(db.Model):
    __tablename__ = 'rooms'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False)
    slug = db.Column(db.String(60), unique=True, nullable=False)
    description = db.Column(db.String(200), default='')
    is_private = db.Column(db.Boolean, default=False)
    is_direct = db.Column(db.Boolean, default=False)  # DM room
    room_color = db.Column(db.String(7), default='#4ECDC4')
    owner_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    messages = db.relationship('Message', backref='room', lazy='dynamic', cascade='all, delete-orphan')
    members = db.relationship('User', secondary=room_members, lazy='dynamic',
                              backref=db.backref('rooms', lazy='dynamic'))

    @property
    def member_count(self):
        return self.members.count()

    @property
    def last_message(self):
        return self.messages.order_by(Message.created_at.desc()).first()

    def to_dict(self):
        last_msg = self.last_message
        return {
            'id': self.id,
            'name': self.name,
            'slug': self.slug,
            'description': self.description,
            'is_private': self.is_private,
            'is_direct': self.is_direct,
            'room_color': self.room_color,
            'member_count': self.member_count,
            'owner_id': self.owner_id,
            'last_message': {
                'content': last_msg.content[:50] if last_msg else None,
                'author': last_msg.author.display_name or last_msg.author.username if last_msg else None,
                'time': last_msg.created_at.strftime('%H:%M') if last_msg else None
            }
        }


class Message(db.Model):
    __tablename__ = 'messages'

    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.Text, nullable=False)
    message_type = db.Column(db.String(20), default='text')  # text, system, image
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    room_id = db.Column(db.Integer, db.ForeignKey('rooms.id'), nullable=False)
    is_edited = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'content': self.content,
            'message_type': self.message_type,
            'user': self.author.to_dict(),
            'room_id': self.room_id,
            'is_edited': self.is_edited,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            'time': self.created_at.strftime('%H:%M')
        }
