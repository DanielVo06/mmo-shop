import jwt
from fastapi import Depends

from app.main import app
from app.models import User
from app.security import require_admin

PW = "matkhau123"

# Route thử chỉ dành cho admin, đăng ký một lần khi import file test
app.add_api_route("/_admin_ping", lambda u=Depends(require_admin): {"ok": True}, methods=["GET"])


def register(client, email="a@b.com", password=PW):
    return client.post("/auth/register", json={"email": email, "password": password})


def test_register_hashes_password_and_issues_api_key(client, session):
    r = register(client)
    assert r.status_code == 201
    user = session.query(User).filter_by(email="a@b.com").one()
    assert user.password_hash != PW
    assert user.password_hash.startswith("$2")  # bcrypt
    assert len(user.api_key) == 32
    assert r.json()["api_key"] == user.api_key
    assert "password" not in r.text


def test_register_duplicate_email_409(client):
    assert register(client).status_code == 201
    assert register(client, email="A@B.com").status_code == 409  # email không phân biệt hoa thường


def test_register_rejects_short_password_and_bad_email(client):
    assert register(client, password="123").status_code == 422
    assert register(client, email="khong-phai-email").status_code == 422


def test_login_returns_jwt(client, session):
    register(client)
    r = client.post("/auth/login", json={"email": "a@b.com", "password": PW})
    assert r.status_code == 200
    token = r.json()["access_token"]
    uid = session.query(User).filter_by(email="a@b.com").one().id
    assert jwt.decode(token, "test-secret", algorithms=["HS256"])["sub"] == str(uid)


def test_login_wrong_password_401(client):
    register(client)
    assert client.post("/auth/login", json={"email": "a@b.com", "password": "sai-mat-khau"}).status_code == 401
    assert client.post("/auth/login", json={"email": "khong@co.com", "password": PW}).status_code == 401


def test_me_requires_valid_token(client):
    register(client)
    token = client.post("/auth/login", json={"email": "a@b.com", "password": PW}).json()["access_token"]
    assert client.get("/auth/me").status_code == 401
    assert client.get("/auth/me", headers={"Authorization": "Bearer rac"}).status_code == 401
    ok = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert ok.status_code == 200 and ok.json()["email"] == "a@b.com"


def test_admin_route_rejects_normal_user_403(client, session):
    register(client)
    token = client.post("/auth/login", json={"email": "a@b.com", "password": PW}).json()["access_token"]
    h = {"Authorization": f"Bearer {token}"}
    assert client.get("/_admin_ping", headers=h).status_code == 403
    session.query(User).filter_by(email="a@b.com").update({"role": "admin"})
    session.commit()
    assert client.get("/_admin_ping", headers=h).status_code == 200
