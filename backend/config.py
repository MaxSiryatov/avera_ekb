from typing import List
import os


class Settings:
    """Simple settings without pydantic-settings to avoid JSON parsing issues"""
    
    def __init__(self):
        self.DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://avera_user:avera_password@db:5432/avera_db")
        self.SECRET_KEY = os.getenv("SECRET_KEY", "change-me-in-production")
        self.ALGORITHM = os.getenv("ALGORITHM", "HS256")
        self.ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "1440"))
        self.TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
        self.TELEGRAM_BOT_USERNAME = os.getenv("TELEGRAM_BOT_USERNAME", "")
        self.TELEGRAM_WEBHOOK_URL = os.getenv("TELEGRAM_WEBHOOK_URL", "")
        self.APP_NAME = os.getenv("APP_NAME", "Avera EKB")
        self.DEBUG = os.getenv("DEBUG", "false").lower() == "true"
        self.ENVIRONMENT = os.getenv("ENVIRONMENT", "production")
        origins_str = os.getenv("ALLOWED_ORIGINS", "https://your-domain.com,https://t.me,https://web.telegram.org")
        self.ALLOWED_ORIGINS: List[str] = [o.strip() for o in origins_str.split(",")]


settings = Settings()
