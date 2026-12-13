from app.models import Transaction, User
from tests.conftest import make_headers
from tests.test_purchase import seed


def test_my_transactions_requires_auth(client):
    assert client.get("/me/transactions").status_code == 401


def test_my_transactions_own_only_newest_first(client, session):
    h = make_headers(client, session, "a@shop.com")
    other = make_headers(client, session, "b@shop.com")
    uid = session.query(User).filter_by(email="a@shop.com").one().id
    oid = session.query(User).filter_by(email="b@shop.com").one().id
    for t, amt, bal in (("topup", 50000, 50000), ("purchase", -10000, 40000), ("refund", 5000, 45000)):
        session.add(Transaction(user_id=uid, type=t, amount=amt, balance_after=bal))
    session.add(Transaction(user_id=oid, type="topup", amount=999, balance_after=999))
    session.commit()
    rows = client.get("/me/transactions", headers=h).json()
    assert [r["type"] for r in rows] == ["refund", "purchase", "topup"]
    assert set(rows[0]) == {"id", "type", "amount", "balance_after", "note", "created_at"}
    assert all(r["amount"] != 999 for r in rows)


def test_orders_include_product_name(client, session):
    h = make_headers(client, session, "a@shop.com")
    session.query(User).filter_by(email="a@shop.com").update({"balance": 10000}); session.commit()
    _, pid = seed(session, balance=0, price=5000, stock=("a|1",), email="seed@shop.com")
    client.post("/buy", json={"product_id": pid, "quantity": 1}, headers=h)
    assert client.get("/orders", headers=h).json()[0]["product_name"] == "Gmail cổ"
