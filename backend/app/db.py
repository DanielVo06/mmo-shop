from typing import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import get_settings

UTC_INIT = {"init_command": "SET time_zone='+00:00'"}  # created_at luôn lưu giờ UTC, không phụ thuộc cấu hình máy chủ
engine = create_engine(get_settings().database_url, pool_pre_ping=True, connect_args=UTC_INIT)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


def get_session() -> Iterator[Session]:
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
