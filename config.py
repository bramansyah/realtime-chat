import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    SECRET_KEY = os.getenv('SECRET_KEY', 'realtime-chat-secret-key-2024')
    SQLALCHEMY_DATABASE_URI = os.getenv('DATABASE_URL', 'sqlite:///chat.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Chat settings
    MAX_MESSAGE_LENGTH = 1000
    MAX_ROOM_NAME_LENGTH = 50
    MAX_USERNAME_LENGTH = 30
    MESSAGES_PER_PAGE = 50

    # File upload untuk avatar
    UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static', 'avatars')
    MAX_AVATAR_SIZE = 2 * 1024 * 1024  # 2MB
    ALLOWED_AVATAR_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

    # Warna avatar default
    AVATAR_COLORS = [
        '#FF6B6B', '#4ECDC4', '#45B7D1', '#96CEB4',
        '#FFEAA7', '#DDA0DD', '#98D8C8', '#F7DC6F',
        '#BB8FCE', '#85C1E9', '#F0B27A', '#82E0AA',
        '#F1948A', '#85929E', '#73C6B6', '#E59866'
    ]
