import pytest

from app.models import Transaction, User
from app.services.topup import apply_topup, parse_memo
from tests.helpers import add_user, run_threads

HEADERS = {"Authorization": "Apikey test-webhook"}


def payload(ref=1001, amount=50000, content="NAP{uid} chuyen tien", kind="in"):
    return {"id": ref, "transferType": kind, "transferAmount": amount, "content": content,
            "gateway": "MBBank", "accountNumber": "0123456789"}  # trường thừa của SePay phải được bỏ qua


@pytest.mark.parametrize("content,expected", [
    ("NAP1024", 1024),
    ("NAP1024 chuyen tien", 1024),
    ("nap1024", 1024),
    ("MBVCB.123456.NAP1024.CT tu NGUYEN VAN A", 1024),
    ("hello", None),
    ("NAP", None),
    ("NAPabc", None),
    ("", None),
    ("NAP99999999999999999999999", None),  # số quá lớn, không thể là id hợp lệ
])
def test_parse_memo(content, expected):
    assert parse_memo(content) == expected


def test_credit_adds_balance_and_logs_transaction(session):
    uid = add_user(session, "a@b.com", balance=1000)
    assert apply_topup(session, "sepay:1", 50000, f"NAP{uid}") == "credited"
    session.expire_all()
    assert session.get(User, uid).balance == 51000
    tx = session.query(Transaction).one()
    assert (tx.user_id, tx.type, tx.amount, tx.balance_after, tx.ref) == (uid, "topup", 50000, 51000, "sepay:1")


def test_same_bank_ref_twice_credits_once(session):
    uid = add_user(session, "a@b.com")
    assert apply_topup(session, "sepay:1", 50000, f"NAP{uid}") == "credited"
    assert apply_topup(session, "sepay:1", 50000, f"NAP{uid}") == "duplicate"
    session.expire_all()
    assert session.get(User, uid).balance == 50000
    assert session.query(Transaction).count() == 1


@pytest.mark.parametrize("content,amount", [("NAP99999", 50000), ("khong co ma", 50000), ("NAP{uid}", 0), ("NAP{uid}", -100)])
def test_unmatched_or_invalid_is_ignored(session, content, amount):
    uid = add_user(session, "a@b.com")
    assert apply_topup(session, "sepay:9", amount, content.format(uid=uid)) == "ignored"
    session.expire_all()
    assert session.get(User, uid).balance == 0
    assert session.query(Transaction).count() == 0


def test_concurrent_same_ref_credits_once(engine, session):
    uid = add_user(session, "a@b.com")
    results = run_threads(engine, [lambda s: apply_topup(s, "sepay:7", 50000, f"NAP{uid}")] * 5)
    assert sorted(results) == ["credited"] + ["duplicate"] * 4
    session.expire_all()
    assert session.get(User, uid).balance == 50000


def test_concurrent_different_refs_all_credited(engine, session):
    uid = add_user(session, "a@b.com")
    jobs = [lambda s, i=i: apply_topup(s, f"sepay:{i}", 10000, f"NAP{uid}") for i in range(1, 6)]
    assert run_threads(engine, jobs) == ["credited"] * 5
    session.expire_all()
    assert session.get(User, uid).balance == 50000  # không mất cập nhật nào


# ---- API ----

@pytest.mark.parametrize("headers", [{}, {"Authorization": "Apikey sai"}, {"Authorization": "Bearer test-webhook"}, {"Authorization": "test-webhook"}])
def test_bad_secret_401(client, session, headers):
    uid = add_user(session, "a@b.com")
    r = client.post("/webhook/bank", json=payload(content=f"NAP{uid}"), headers=headers)
    assert r.status_code == 401
    session.expire_all()
    assert session.get(User, uid).balance == 0
    assert client.post("/webhook/bank", json={}, headers=headers).status_code == 401  # chưa xác thực thì không lộ lỗi 422


def test_webhook_credits_and_prefixes_ref(client, session):
    uid = add_user(session, "a@b.com")
    r = client.post("/webhook/bank", json=payload(ref=555, content=f"NAP{uid}"), headers=HEADERS)
    assert r.status_code == 200 and r.json() == {"success": True, "result": "credited"}
    session.expire_all()
    assert session.get(User, uid).balance == 50000
    assert session.query(Transaction).one().ref == "sepay:555"


def test_webhook_delivered_twice_credits_once(client, session):
    uid = add_user(session, "a@b.com")
    body = payload(ref=777, content=f"NAP{uid}")
    assert client.post("/webhook/bank", json=body, headers=HEADERS).json()["result"] == "credited"
    again = client.post("/webhook/bank", json=body, headers=HEADERS)
    assert again.status_code == 200 and again.json()["result"] == "duplicate"
    session.expire_all()
    assert session.get(User, uid).balance == 50000


def test_webhook_outgoing_transfer_ignored(client, session):
    uid = add_user(session, "a@b.com")
    r = client.post("/webhook/bank", json=payload(content=f"NAP{uid}", kind="out"), headers=HEADERS)
    assert r.status_code == 200 and r.json()["result"] == "ignored"
    session.expire_all()
    assert session.get(User, uid).balance == 0 and session.query(Transaction).count() == 0


def test_webhook_unknown_memo_or_user_is_200_not_500(client, session):
    add_user(session, "a@b.com")
    for content in ("NAP424242", "chuyen tien an trua", ""):
        r = client.post("/webhook/bank", json=payload(content=content), headers=HEADERS)
        assert r.status_code == 200 and r.json()["result"] == "ignored"
