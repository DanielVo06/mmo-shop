from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import text

from app.models import Product, ProductStock, Transaction, User
from app.services.purchase import purchase
from app.services.refund import AlreadyRefunded, NotSold, StockNotFound, refund_dead
from app.services.stats import LOW_STOCK_THRESHOLD, dashboard, shop_day_start
from tests.helpers import add_user, fresh, run_threads
from tests.test_purchase import seed


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def test_app_db_session_runs_in_utc():
    from app.db import engine
    with engine.connect() as c:
        assert c.execute(text("SELECT @@session.time_zone")).scalar() == "+00:00"


def test_shop_day_start_uses_vietnam_midnight():
    # 20:00 UTC ngày 12 = 03:00 ngày 13 giờ Việt Nam -> ngày mới bắt đầu lúc 17:00 UTC ngày 12
    assert shop_day_start(datetime(2026, 12, 12, 20, 0)) == datetime(2026, 12, 12, 17, 0)
    # 10:00 UTC ngày 12 = 17:00 ngày 12 giờ Việt Nam -> ngày bắt đầu lúc 17:00 UTC ngày 11
    assert shop_day_start(datetime(2026, 12, 12, 10, 0)) == datetime(2026, 12, 11, 17, 0)


def add_tx(session, uid, type_, amount, when):
    session.add(Transaction(user_id=uid, type=type_, amount=amount, balance_after=0, created_at=when))


def make_stock_product(session, name, n_available, n_sold=0, n_dead=0):
    uid, pid = seed(session, balance=0, price=1000, stock=(), email=f"{name}@s.com")
    for status, n in (("available", n_available), ("sold", n_sold), ("dead", n_dead)):
        for i in range(n):
            session.add(ProductStock(product_id=pid, account_data=f"{name}-{status}-{i}", data_hash=f"{name}-{status}-{i}".ljust(64, "0"), status=status))
    session.commit()
    return pid


def test_dashboard_numbers(session):
    u1 = add_user(session, "u1@s.com", balance=3000)
    u2 = add_user(session, "u2@s.com", balance=7000)
    admin = add_user(session, "admin@s.com", balance=99999)
    session.query(User).filter_by(id=admin).update({"role": "admin"}); session.commit()
    now = utcnow()
    add_tx(session, u1, "purchase", -10000, now)
    add_tx(session, u1, "refund", 2000, now)
    add_tx(session, u1, "purchase", -50000, now - timedelta(days=2))  # hôm trước: không tính
    add_tx(session, u2, "topup", 100000, now)                          # nạp tiền không phải doanh thu
    session.commit()
    big = make_stock_product(session, "big", n_available=LOW_STOCK_THRESHOLD + 1)
    edge = make_stock_product(session, "edge", n_available=LOW_STOCK_THRESHOLD, n_sold=4, n_dead=2)
    empty = make_stock_product(session, "empty", n_available=0, n_sold=3)
    result = dashboard(session)
    assert result["revenue_today"] == 8000          # 10000 bán - 2000 hoàn
    assert result["total_user_balance"] == 10000    # chỉ khách (role user), không tính admin
    assert [(p["product_id"], p["in_stock"]) for p in result["low_stock"]] == [(empty, 0), (edge, LOW_STOCK_THRESHOLD)]
    assert big not in [p["product_id"] for p in result["low_stock"]]
    assert set(result["low_stock"][0]) == {"product_id", "name", "in_stock"}


def test_dashboard_empty_shop(session):
    assert dashboard(session) == {"revenue_today": 0, "total_user_balance": 0, "low_stock": []}


def bought(session, balance=20000, price=5000, qty=2):
    uid, pid = seed(session, balance=balance, price=price, stock=("a|1", "b|2", "c|3"))
    order = purchase(session, uid, pid, qty)
    stocks = session.query(ProductStock).filter_by(order_id=order.id).order_by(ProductStock.id).all()
    session.expire_all()
    return uid, pid, order, stocks


def test_refund_credits_price_once(session):
    uid, pid, order, stocks = bought(session)  # còn 10000
    assert refund_dead(session, stocks[0].id) == 5000
    session.expire_all()
    assert session.get(User, uid).balance == 15000
    assert session.get(ProductStock, stocks[0].id).status == "dead"
    tx = session.query(Transaction).filter_by(type="refund").one()
    assert (tx.user_id, tx.amount, tx.balance_after) == (uid, 5000, 15000)
    with pytest.raises(AlreadyRefunded):
        refund_dead(session, stocks[0].id)
    session.expire_all()
    assert session.get(User, uid).balance == 15000
    assert session.query(Transaction).filter_by(type="refund").count() == 1


def test_refund_uses_price_paid_not_current_price(session):
    uid, pid, order, stocks = bought(session, price=5000)
    session.query(Product).filter_by(id=pid).update({"price": 9000}); session.commit()
    assert refund_dead(session, stocks[0].id) == 5000


def test_refund_unsold_stock_rejected(session):
    uid, pid, order, stocks = bought(session, qty=1)
    available = session.query(ProductStock).filter_by(status="available").first()
    with pytest.raises(NotSold):
        refund_dead(session, available.id)
    session.expire_all()
    assert session.get(User, uid).balance == 15000 and session.query(Transaction).filter_by(type="refund").count() == 0


def test_refund_unknown_stock(session):
    with pytest.raises(StockNotFound):
        refund_dead(session, 424242)


def test_concurrent_refund_credits_once(engine, session):
    uid, pid, order, stocks = bought(session)
    stock_id = stocks[0].id  # lấy id trước, không đụng vào session chính từ các luồng
    results = run_threads(engine, [lambda s: refund_dead(s, stock_id)] * 4)
    assert sorted(results) == ["AlreadyRefunded"] * 3 + ["ok"], results
    check = fresh(engine)  # kết nối mới: thấy dữ liệu thật trong database
    assert check.get(User, uid).balance == 15000
    assert check.query(Transaction).filter_by(type="refund").count() == 1
    check.close()


# ---- API ----

def test_admin_ops_endpoints_require_admin(client, user_headers):
    assert client.get("/admin/dashboard").status_code == 401
    assert client.get("/admin/dashboard", headers=user_headers).status_code == 403
    assert client.post("/admin/stock/1/dead", headers=user_headers).status_code == 403


def test_dashboard_api(client, session, admin_headers):
    r = client.get("/admin/dashboard", headers=admin_headers)
    assert r.status_code == 200 and set(r.json()) == {"revenue_today", "total_user_balance", "low_stock"}


def test_mark_dead_api(client, session, admin_headers):
    uid, pid, order, stocks = bought(session)
    ok = client.post(f"/admin/stock/{stocks[0].id}/dead", headers=admin_headers)
    assert ok.status_code == 200 and ok.json() == {"refunded": 5000}
    assert client.post(f"/admin/stock/{stocks[0].id}/dead", headers=admin_headers).status_code == 409
    available = session.query(ProductStock).filter_by(status="available").first()
    assert client.post(f"/admin/stock/{available.id}/dead", headers=admin_headers).status_code == 409
    assert client.post("/admin/stock/424242/dead", headers=admin_headers).status_code == 404
