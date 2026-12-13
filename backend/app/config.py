import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    database_url: str
    jwt_secret: str
    webhook_secret: str
    telegram_token: str
    telegram_chat_id: str
    shop_utc_offset_hours: int


def get_settings() -> Settings:
    return Settings(
        database_url=os.environ.get("DATABASE_URL", "mysql+pymysql://mmo:mmo@127.0.0.1:3306/mmo_test"),
        jwt_secret=os.environ.get("JWT_SECRET", "dev-secret"),
        webhook_secret=os.environ.get("WEBHOOK_SECRET", "dev-webhook"),
        telegram_token=os.environ.get("TELEGRAM_TOKEN", ""),
        telegram_chat_id=os.environ.get("TELEGRAM_CHAT_ID", ""),
        shop_utc_offset_hours=int(os.environ.get("SHOP_UTC_OFFSET_HOURS", "7")),
    )
