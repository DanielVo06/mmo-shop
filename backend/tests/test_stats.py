from datetime import datetime

from app.models import Transaction
from app.services.stats import daily_stats
from tests.helpers import add_user

NOW = datetime(2026, 12, 13, 10, 0)  # 17:00 ngày 13 giờ Việt Nam


def tx(session, uid, type_, amount, when):
    session.add(Transaction(user_id=uid, type=type_, amount=amount, balance_after=0, created_at=when))


def test_daily_stats_groups_by_shop_day_and_fills_gaps(session):
    uid = add_user(session, "an@x.com")
    tx(session, uid, "purchase", -10000, datetime(2026, 12, 12, 20, 0))   # 03:00 ngày 13 (VN)
    tx(session, uid, "purchase", -5000, datetime(2026, 12, 12, 16, 59))   # 23:59 ngày 12 (VN)
    tx(session, uid, "refund", 2000, datetime(2026, 12, 13, 9, 0))        # ngày 13
    tx(session, uid, "topup", 100000, datetime(2026, 12, 13, 1, 0))       # ngày 13
    tx(session, uid, "adjust", 777, datetime(2026, 12, 13, 1, 0))         # điều chỉnh tay: không tính
    tx(session, uid, "purchase", -9999, datetime(2026, 12, 10, 5, 0))     # ngoài khoảng 3 ngày
    session.commit()
    rows = daily_stats(session, 3, now_utc=NOW)
    assert [r["date"] for r in rows] == ["2026-12-11", "2026-12-12", "2026-12-13"]
    assert rows[0] == {"date": "2026-12-11", "orders": 0, "sales": 0, "refunds": 0, "net": 0, "topups": 0}
    assert rows[1] == {"date": "2026-12-12", "orders": 1, "sales": 5000, "refunds": 0, "net": 5000, "topups": 0}
    assert rows[2] == {"date": "2026-12-13", "orders": 1, "sales": 10000, "refunds": 2000, "net": 8000, "topups": 100000}


def test_stats_api(client, session, admin_headers, user_headers):
    r = client.get("/admin/stats?days=7", headers=admin_headers)
    assert r.status_code == 200 and len(r.json()) == 7 and set(r.json()[0]) == {"date", "orders", "sales", "refunds", "net", "topups"}
    assert client.get("/admin/stats", headers=admin_headers).status_code == 200
    assert client.get("/admin/stats?days=0", headers=admin_headers).status_code == 422
    assert client.get("/admin/stats?days=366", headers=admin_headers).status_code == 422
    assert client.get("/admin/stats", headers=user_headers).status_code == 403
    assert client.get("/admin/stats").status_code == 401
