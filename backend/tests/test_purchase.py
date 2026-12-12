import hashlib
import threading

import pytest
from sqlalchemy.orm import sessionmaker

from app.models import Category, Order, Product, ProductStock, Transaction, User
from app.services.purchase import (
    InsufficientBalance, InvalidQuantity, OutOfStock, ProductNotFound, get_order_accounts, purchase,
)
from tests.conftest import make_headers


def seed(session, balance=20000, price=5000, stock=("a|1", "b|2", "c|3"), email="khach@shop.com"):
    """Tạo 1 user, 1 sản phẩm và các dòng kho available. Trả về (user_id, product_id)."""
    user = User(email=email, password_hash="x", api_key=email[:1] * 32 if email == "khach@shop.com" else hashlib.md5(email.encode()).hexdigest(), balance=balance)
    cat = session.query(Category).first() or Category(name="Gmail")
    session.add_all([user, cat]); session.flush()
    product = Product(category_id=cat.id, name="Gmail cổ", description="", price=price)
    session.add(product); session.flush()
    for line in stock:
        session.add(ProductStock(product_id=product.id, account_data=line,
                                 data_hash=hashlib.sha256(line.encode()).hexdigest()))
    session.commit()
    return user.id, product.id


def add_user(session, email, balance):
    u = User(email=email, password_hash="x", api_key=hashlib.md5(email.encode()).hexdigest(), balance=balance)
    session.add(u); session.commit()
    return u.id


def fresh(engine):
    return sessionmaker(bind=engine, expire_on_commit=False)()


def test_purchase_success_moves_stock_and_balance(session):
    uid, pid = seed(session, balance=20000, price=5000)
    order = purchase(session, uid, pid, 2)
    assert (order.quantity, order.total) == (2, 10000)
    assert session.get(User, uid).balance == 10000
    sold = session.query(ProductStock).filter_by(status="sold").all()
    assert len(sold) == 2 and all(s.order_id == order.id for s in sold)
    assert session.query(ProductStock).filter_by(status="available").count() == 1
    tx = session.query(Transaction).one()
    assert (tx.type, tx.amount, tx.balance_after, tx.user_id) == ("purchase", -10000, 10000, uid)
    assert len(get_order_accounts(session, order.id)) == 2


@pytest.mark.parametrize("qty", [0, -5, -1])
def test_non_positive_quantity_rejected_balance_unchanged(session, qty):
    uid, pid = seed(session, balance=20000)
    with pytest.raises(InvalidQuantity):
        purchase(session, uid, pid, qty)
    assert session.get(User, uid).balance == 20000
    assert session.query(Order).count() == 0 and session.query(Transaction).count() == 0
    assert session.query(ProductStock).filter_by(status="available").count() == 3


def test_insufficient_balance_rolls_back(session):
    uid, pid = seed(session, balance=9999, price=5000)
    with pytest.raises(InsufficientBalance):
        purchase(session, uid, pid, 2)
    assert session.get(User, uid).balance == 9999
    assert session.query(ProductStock).filter_by(status="available").count() == 3
    assert session.query(Order).count() == 0


def test_out_of_stock_when_quantity_exceeds_available(session):
    uid, pid = seed(session, balance=100000, stock=("a|1", "b|2"))
    with pytest.raises(OutOfStock):
        purchase(session, uid, pid, 3)
    assert session.get(User, uid).balance == 100000
    assert session.query(ProductStock).filter_by(status="available").count() == 2


def test_dead_and_sold_rows_are_never_sold_again(session):
    uid, pid = seed(session, balance=100000, stock=("a|1", "b|2", "c|3"))
    first = purchase(session, uid, pid, 2)
    with pytest.raises(OutOfStock):
        purchase(session, uid, pid, 2)  # chỉ còn 1 dòng
    second = purchase(session, uid, pid, 1)
    a, b = get_order_accounts(session, first.id), get_order_accounts(session, second.id)
    assert set(a).isdisjoint(b) and len(a) + len(b) == 3


def test_unknown_product(session):
    uid, _ = seed(session)
    with pytest.raises(ProductNotFound):
        purchase(session, uid, 99999, 1)


def test_purchase_uses_locked_fresh_balance_not_stale_session(engine, session):
    uid, pid = seed(session, balance=20000, price=5000)
    session.get(User, uid)  # session giữ bản cũ của user trong bộ nhớ (như get_current_user)
    other = fresh(engine)
    other.query(User).filter_by(id=uid).update({"balance": 0})  # nơi khác vừa tiêu hết tiền
    other.commit(); other.close()
    with pytest.raises(InsufficientBalance):
        purchase(session, uid, pid, 1)


def run_threads(engine, jobs):
    """jobs: list các hàm nhận session; chạy đồng thời, trả về danh sách kết quả ('ok' hoặc tên lỗi)."""
    barrier, results = threading.Barrier(len(jobs)), []

    def worker(job):
        s = fresh(engine)
        try:
            barrier.wait()
            job(s)
            results.append("ok")
        except Exception as e:  # noqa: BLE001
            results.append(type(e).__name__)
        finally:
            s.close()

    threads = [threading.Thread(target=worker, args=(j,)) for j in jobs]
    [t.start() for t in threads]; [t.join() for t in threads]
    return results


def test_two_buyers_last_item(engine, session):
    u1, pid = seed(session, balance=10000, price=5000, stock=("only|1",))
    u2 = add_user(session, "khach2@shop.com", 10000)
    results = run_threads(engine, [lambda s: purchase(s, u1, pid, 1), lambda s: purchase(s, u2, pid, 1)])
    assert sorted(results) == ["OutOfStock", "ok"]
    session.expire_all()
    balances = sorted([session.get(User, u1).balance, session.get(User, u2).balance])
    assert balances == [5000, 10000]  # đúng một người bị trừ tiền, một lần
    assert session.query(ProductStock).filter_by(status="sold").count() == 1
    assert session.query(Order).count() == 1 and session.query(Transaction).count() == 1


def test_many_buyers_limited_stock(engine, session):
    u0, pid = seed(session, balance=5000, price=5000, stock=("a|1", "b|2", "c|3"))
    users = [u0] + [add_user(session, f"k{i}@shop.com", 5000) for i in range(1, 10)]
    results = run_threads(engine, [lambda s, u=u: purchase(s, u, pid, 1) for u in users])
    assert results.count("ok") == 3 and results.count("OutOfStock") == 7, results
    session.expire_all()
    assert session.query(ProductStock).filter_by(status="sold").count() == 3
    assert sum(session.get(User, u).balance for u in users) == 10 * 5000 - 3 * 5000
    assert session.query(Order).count() == 3


def test_same_user_cannot_double_spend(engine, session):
    uid, pid = seed(session, balance=5000, price=5000, stock=("a|1", "b|2", "c|3", "d|4", "e|5"))
    results = run_threads(engine, [lambda s: purchase(s, uid, pid, 1)] * 4)
    assert results.count("ok") == 1 and results.count("InsufficientBalance") == 3, results
    session.expire_all()
    assert session.get(User, uid).balance == 0


# ---- API ----

def test_buy_api_rejects_non_positive_quantity(client, session, user_headers):
    _, pid = seed(session, email="seed@shop.com")
    for qty in (0, -5):
        assert client.post("/buy", json={"product_id": pid, "quantity": qty}, headers=user_headers).status_code == 422


def test_buy_api_flow_and_errors(client, session):
    headers = make_headers(client, session, "mua@shop.com")
    uid = session.query(User).filter_by(email="mua@shop.com").one().id
    _, pid = seed(session, balance=0, price=5000, stock=("a|1", "b|2"), email="seed@shop.com")
    assert client.post("/buy", json={"product_id": pid, "quantity": 1}).status_code == 401
    assert client.post("/buy", json={"product_id": pid, "quantity": 1}, headers=headers).status_code == 402
    session.query(User).filter_by(id=uid).update({"balance": 20000}); session.commit()
    assert client.post("/buy", json={"product_id": 99999, "quantity": 1}, headers=headers).status_code == 404
    assert client.post("/buy", json={"product_id": pid, "quantity": 3}, headers=headers).status_code == 409
    ok = client.post("/buy", json={"product_id": pid, "quantity": 2}, headers=headers)
    assert ok.status_code == 200
    assert sorted(ok.json()["accounts"]) == ["a|1", "b|2"]
    orders = client.get("/orders", headers=headers).json()
    assert len(orders) == 1 and orders[0]["quantity"] == 2 and sorted(orders[0]["accounts"]) == ["a|1", "b|2"]
    assert client.get("/orders").status_code == 401


def test_orders_only_show_own_accounts(client, session):
    h1 = make_headers(client, session, "u1@shop.com")
    h2 = make_headers(client, session, "u2@shop.com")
    session.query(User).filter_by(email="u1@shop.com").update({"balance": 10000}); session.commit()
    _, pid = seed(session, balance=0, price=5000, stock=("a|1",), email="seed@shop.com")
    assert client.post("/buy", json={"product_id": pid, "quantity": 1}, headers=h1).status_code == 200
    assert client.get("/orders", headers=h2).json() == []
