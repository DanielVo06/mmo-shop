import os
from pathlib import Path

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

os.environ.setdefault("DATABASE_URL", "mysql+pymysql://mmo:mmo@127.0.0.1:3306/mmo_test")
os.environ.setdefault("JWT_SECRET", "test-secret")
os.environ.setdefault("WEBHOOK_SECRET", "test-webhook")

SCHEMA = Path(__file__).resolve().parents[1] / "app" / "schema.sql"
TABLES = ["transactions", "orders", "product_stocks", "products", "categories", "users"]


@pytest.fixture(scope="session")
def engine():
    eng = create_engine(os.environ["DATABASE_URL"], pool_pre_ping=True, connect_args={"init_command": "SET time_zone='+00:00'"})
    with eng.begin() as c:
        c.execute(text("SET FOREIGN_KEY_CHECKS=0"))
        for t in TABLES:
            c.execute(text(f"DROP TABLE IF EXISTS {t}"))
        c.execute(text("SET FOREIGN_KEY_CHECKS=1"))
        if SCHEMA.exists():
            for stmt in SCHEMA.read_text().split(";"):
                if stmt.strip():
                    c.execute(text(stmt))
    yield eng


@pytest.fixture()
def session(engine):
    Session = sessionmaker(bind=engine, expire_on_commit=False)
    s = Session()
    yield s
    s.close()
    # Dọn dữ liệu sau mỗi test (không dùng rollback để test đồng thời ở Task 4 vẫn thấy dữ liệu đã commit)
    with engine.begin() as c:
        c.execute(text("SET FOREIGN_KEY_CHECKS=0"))
        for t in TABLES:
            c.execute(text(f"TRUNCATE TABLE {t}"))
        c.execute(text("SET FOREIGN_KEY_CHECKS=1"))


@pytest.fixture()
def client(engine, session):
    from fastapi.testclient import TestClient
    from app.main import app
    return TestClient(app)


def make_headers(client, session, email, role="user", password="matkhau123"):
    """Đăng ký, (tùy chọn) nâng quyền, đăng nhập, trả về header Authorization."""
    from app.models import User
    client.post("/auth/register", json={"email": email, "password": password})
    if role != "user":
        session.query(User).filter_by(email=email).update({"role": role})
        session.commit()
    token = client.post("/auth/login", json={"email": email, "password": password}).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def admin_headers(client, session):
    return make_headers(client, session, "admin@shop.com", role="admin")


@pytest.fixture()
def user_headers(client, session):
    return make_headers(client, session, "khach@shop.com")


@pytest.fixture(autouse=True)
def _reset_rate_limits():
    """Bộ đếm rate limit nằm trong bộ nhớ: xóa trước mỗi test để các test không ảnh hưởng nhau."""
    try:
        from app.limiter import limiter
        limiter.reset()
    except ImportError:
        pass
    yield
