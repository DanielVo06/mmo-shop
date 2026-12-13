import httpx
import pytest

from app.models import Transaction, User
from app.services.topup import apply_topup
from app.services.users import adjust_balance
from tests.conftest import make_headers
from tests.helpers import add_user, run_threads

ADMIN_ROUTES = [("get", "/admin/users"), ("get", "/admin/users/1"), ("post", "/admin/users/1/adjust"), ("post", "/admin/users/1/active")]


def uid_of(session, email):
    return session.query(User).filter_by(email=email).one().id


def adjust(client, headers, uid, amount, note="Khách ghi sai nội dung"):
    return client.post(f"/admin/users/{uid}/adjust", json={"amount": amount, "note": note}, headers=headers)


def test_user_admin_routes_require_admin(client, user_headers):
    for method, url in ADMIN_ROUTES:
        assert getattr(client, method)(url).status_code == 401
        assert getattr(client, method)(url, headers=user_headers).status_code == 403


def test_list_users_search_fields_and_paging(client, session, admin_headers):
    for e in ("an@x.com", "binh@x.com", "chi@x.com"):
        add_user(session, e, balance=1000)
    r = client.get("/admin/users", headers=admin_headers)
    assert r.status_code == 200 and len(r.json()) == 4  # 3 khách + admin
    assert set(r.json()[0]) == {"id", "email", "balance", "role", "is_active", "created_at"}
    assert "password" not in r.text and "api_key" not in r.text
    ids = [u["id"] for u in r.json()]
    assert ids == sorted(ids, reverse=True)
    assert [u["email"] for u in client.get("/admin/users?q=binh", headers=admin_headers).json()] == ["binh@x.com"]
    assert client.get("/admin/users?q=%25", headers=admin_headers).json() == []  # ký tự % không phải ký tự đại diện
    assert len(client.get("/admin/users?limit=2&offset=1", headers=admin_headers).json()) == 2


def test_user_detail_with_transactions(client, session, admin_headers):
    uid = add_user(session, "an@x.com", balance=500)
    for t, amt in (("topup", 500), ("purchase", -100)):
        session.add(Transaction(user_id=uid, type=t, amount=amt, balance_after=0))
    session.commit()
    d = client.get(f"/admin/users/{uid}", headers=admin_headers).json()
    assert d["user"]["email"] == "an@x.com" and d["user"]["balance"] == 500
    assert [t["type"] for t in d["transactions"]] == ["purchase", "topup"]
    assert client.get("/admin/users/99999", headers=admin_headers).status_code == 404


def test_adjust_credit_debit_and_user_sees_note(client, session, admin_headers):
    h = make_headers(client, session, "khach2@x.com")
    uid = uid_of(session, "khach2@x.com")
    r = adjust(client, admin_headers, uid, 50000)
    assert r.status_code == 200 and r.json() == {"balance": 50000}
    assert adjust(client, admin_headers, uid, -20000, "Trừ nhầm").json() == {"balance": 30000}
    session.commit()  # kết thúc giao dịch cũ để thấy dữ liệu mới
    tx = session.query(Transaction).filter_by(user_id=uid, type="adjust").order_by(Transaction.id).all()
    assert [(t.amount, t.balance_after, t.note) for t in tx] == [(50000, 50000, "Khách ghi sai nội dung"), (-20000, 30000, "Trừ nhầm")]
    mine = client.get("/me/transactions", headers=h).json()
    assert mine[0]["type"] == "adjust" and mine[0]["note"] == "Trừ nhầm"


def test_adjust_rejects_bad_input_and_overdraw(client, session, admin_headers):
    uid = add_user(session, "an@x.com", balance=10000)
    assert adjust(client, admin_headers, uid, -10001).status_code == 409
    assert adjust(client, admin_headers, uid, 0).status_code == 422
    assert adjust(client, admin_headers, uid, 100_000_001).status_code == 422
    assert adjust(client, admin_headers, uid, 1000, note="  ").status_code == 422
    assert adjust(client, admin_headers, 99999, 1000).status_code == 404
    session.commit(); session.expire_all()
    assert session.get(User, uid).balance == 10000 and session.query(Transaction).count() == 0


def test_concurrent_adjustments_all_apply(engine, session):
    uid = add_user(session, "an@x.com")
    assert run_threads(engine, [lambda s: adjust_balance(s, uid, 1000, "x") and None] * 5) == ["ok"] * 5
    session.commit(); session.expire_all()
    assert session.get(User, uid).balance == 5000


def test_ban_blocks_login_and_existing_token_then_unban(client, session, admin_headers, user_headers):
    uid = uid_of(session, "khach@shop.com")
    assert client.post(f"/admin/users/{uid}/active", json={"active": False}, headers=admin_headers).status_code == 200
    assert client.get("/auth/me", headers=user_headers).status_code == 403
    assert client.post("/auth/login", json={"email": "khach@shop.com", "password": "matkhau123"}).status_code == 403
    assert client.post("/auth/login", json={"email": "khach@shop.com", "password": "saimatkhau1"}).status_code == 401
    row = next(u for u in client.get("/admin/users", headers=admin_headers).json() if u["id"] == uid)
    assert row["is_active"] is False
    client.post(f"/admin/users/{uid}/active", json={"active": True}, headers=admin_headers)
    assert client.get("/auth/me", headers=user_headers).status_code == 200
    assert client.post("/auth/login", json={"email": "khach@shop.com", "password": "matkhau123"}).status_code == 200


def test_cannot_ban_yourself(client, session, admin_headers):
    me = uid_of(session, "admin@shop.com")
    assert client.post(f"/admin/users/{me}/active", json={"active": False}, headers=admin_headers).status_code == 409
    assert client.get("/auth/me", headers=admin_headers).status_code == 200


def test_banned_user_still_receives_topup(client, session, admin_headers, user_headers):
    uid = uid_of(session, "khach@shop.com")
    client.post(f"/admin/users/{uid}/active", json={"active": False}, headers=admin_headers)
    assert apply_topup(session, "sepay:1", 50000, f"NAP{uid}") == "credited"  # tiền thật đã vào, vẫn phải ghi nhận


def test_adjust_sends_telegram_with_admin_email(client, session, admin_headers, monkeypatch):
    monkeypatch.setenv("TELEGRAM_TOKEN", "t"); monkeypatch.setenv("TELEGRAM_CHAT_ID", "c")
    sent = []
    monkeypatch.setattr(httpx, "post", lambda url, **k: sent.append(k["json"]["text"]) or type("R", (), {"status_code": 200})())
    uid = add_user(session, "an@x.com")
    adjust(client, admin_headers, uid, 50000)
    assert len(sent) == 1 and "admin@shop.com" in sent[0] and "an@x.com" in sent[0] and "50.000" in sent[0]
