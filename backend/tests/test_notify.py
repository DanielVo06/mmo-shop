import logging

import httpx
import pytest
from sqlalchemy import text

from app.models import User
from app.services.notify import LARGE_ORDER_VND, send_telegram
from app.services.purchase import purchase
from app.services.stats import LOW_STOCK_THRESHOLD
from app.services.topup import apply_topup
from tests.helpers import add_user
from tests.test_purchase import seed

TOKEN, CHAT = "123456:SECRET-TOKEN", "-1001"


class FakeResponse:
    def __init__(self, status_code=200):
        self.status_code = status_code


@pytest.fixture()
def tg(monkeypatch):
    """Bật Telegram giả: ghi lại mọi lần gọi httpx.post, không ra mạng thật."""
    monkeypatch.setenv("TELEGRAM_TOKEN", TOKEN)
    monkeypatch.setenv("TELEGRAM_CHAT_ID", CHAT)
    calls = []

    def fake_post(url, **kwargs):
        calls.append({"url": url, **kwargs})
        return FakeResponse()

    monkeypatch.setattr(httpx, "post", fake_post)
    return calls


def texts(calls):
    return [c["json"]["text"] for c in calls]


def test_send_telegram_posts_to_bot_api_with_timeout(tg):
    send_telegram("xin chào")
    assert len(tg) == 1
    assert tg[0]["url"] == f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    assert tg[0]["json"] == {"chat_id": CHAT, "text": "xin chào"}
    assert 0 < tg[0]["timeout"] <= 5


def test_unconfigured_telegram_does_nothing(monkeypatch):
    monkeypatch.delenv("TELEGRAM_TOKEN", raising=False)
    monkeypatch.delenv("TELEGRAM_CHAT_ID", raising=False)
    monkeypatch.setattr(httpx, "post", lambda *a, **k: pytest.fail("không được gọi mạng khi chưa cấu hình"))
    send_telegram("x")


@pytest.mark.parametrize("failure", [httpx.ConnectError(f"boom {TOKEN}"), httpx.ReadTimeout("slow"), RuntimeError("lạ")])
def test_send_telegram_swallows_errors_and_never_logs_token(monkeypatch, caplog, failure):
    monkeypatch.setenv("TELEGRAM_TOKEN", TOKEN)
    monkeypatch.setenv("TELEGRAM_CHAT_ID", CHAT)

    def boom(*a, **k):
        raise failure

    monkeypatch.setattr(httpx, "post", boom)
    with caplog.at_level(logging.DEBUG):
        send_telegram("x")  # không ném lỗi
    assert TOKEN not in caplog.text and "SECRET-TOKEN" not in caplog.text


def test_non_200_is_logged_not_raised(monkeypatch, caplog):
    monkeypatch.setenv("TELEGRAM_TOKEN", TOKEN)
    monkeypatch.setenv("TELEGRAM_CHAT_ID", CHAT)
    monkeypatch.setattr(httpx, "post", lambda *a, **k: FakeResponse(400))
    with caplog.at_level(logging.WARNING):
        send_telegram("x")
    assert "400" in caplog.text and TOKEN not in caplog.text


# ---- nạp tiền ----

def test_topup_sends_message(session, tg):
    uid = add_user(session, "khach@shop.com", balance=100000)
    assert apply_topup(session, "sepay:1", 50000, f"NAP{uid}") == "credited"
    assert len(tg) == 1
    msg = texts(tg)[0]
    assert "khach@shop.com" in msg and "50.000" in msg and "150.000" in msg


def test_duplicate_topup_is_silent(session, tg):
    uid = add_user(session, "khach@shop.com")
    apply_topup(session, "sepay:1", 50000, f"NAP{uid}")
    apply_topup(session, "sepay:1", 50000, f"NAP{uid}")
    assert len(tg) == 1


@pytest.mark.parametrize("content", ["khong co ma", "NAP424242"])
def test_unmatched_money_alerts_admin(session, tg, content):
    assert apply_topup(session, "sepay:2", 70000, content) == "ignored"
    assert len(tg) == 1
    assert "KHÔNG khớp" in texts(tg)[0] and "70.000" in texts(tg)[0] and "sepay:2" in texts(tg)[0]


def test_zero_amount_is_silent(session, tg):
    apply_topup(session, "sepay:3", 0, "khong co ma")
    assert tg == []


def test_message_is_sent_after_commit(engine, session, monkeypatch):
    monkeypatch.setenv("TELEGRAM_TOKEN", TOKEN)
    monkeypatch.setenv("TELEGRAM_CHAT_ID", CHAT)
    uid = add_user(session, "khach@shop.com")
    seen = []

    def fake_post(url, **kwargs):
        with engine.connect() as c:  # kết nối khác: chỉ thấy dữ liệu đã COMMIT
            seen.append(c.execute(text("SELECT balance FROM users WHERE id=:i"), {"i": uid}).scalar())
        return FakeResponse()

    monkeypatch.setattr(httpx, "post", fake_post)
    apply_topup(session, "sepay:4", 50000, f"NAP{uid}")
    assert seen == [50000]


def test_telegram_failure_does_not_break_topup(session, monkeypatch):
    monkeypatch.setenv("TELEGRAM_TOKEN", TOKEN)
    monkeypatch.setenv("TELEGRAM_CHAT_ID", CHAT)
    monkeypatch.setattr(httpx, "post", lambda *a, **k: (_ for _ in ()).throw(httpx.ConnectError("down")))
    uid = add_user(session, "khach@shop.com")
    assert apply_topup(session, "sepay:5", 50000, f"NAP{uid}") == "credited"
    session.expire_all()
    assert session.get(User, uid).balance == 50000


# ---- mua hàng ----

def many(n):
    return tuple(f"acc|{i}" for i in range(n))


def test_large_order_sends_message(session, tg):
    price = LARGE_ORDER_VND // 2
    uid, pid = seed(session, balance=price * 2, price=price, stock=many(LOW_STOCK_THRESHOLD + 10))
    purchase(session, uid, pid, 2)  # đúng bằng ngưỡng đơn lớn
    assert len(tg) == 1
    assert "Đơn lớn" in texts(tg)[0] and "1.000.000" in texts(tg)[0]


def test_small_order_with_plenty_of_stock_is_silent(session, tg):
    uid, pid = seed(session, balance=100000, price=5000, stock=many(LOW_STOCK_THRESHOLD + 10))
    purchase(session, uid, pid, 1)
    assert tg == []


def test_order_just_below_threshold_is_silent(session, tg):
    price = (LARGE_ORDER_VND - 1) // 2
    uid, pid = seed(session, balance=price * 2, price=price, stock=many(LOW_STOCK_THRESHOLD + 10))
    purchase(session, uid, pid, 2)
    assert tg == []


def test_low_stock_alert_after_purchase(session, tg):
    uid, pid = seed(session, balance=100000, price=5000, stock=many(LOW_STOCK_THRESHOLD + 2))
    purchase(session, uid, pid, 1)  # còn LOW_STOCK_THRESHOLD + 1: chưa báo
    assert tg == []
    purchase(session, uid, pid, 1)  # còn đúng LOW_STOCK_THRESHOLD: báo
    assert len(tg) == 1 and "Sắp hết hàng" in texts(tg)[0] and "Gmail cổ" in texts(tg)[0]


def test_sold_out_alert(session, tg):
    uid, pid = seed(session, balance=100000, price=5000, stock=("a|1",))
    purchase(session, uid, pid, 1)
    assert any("HẾT HÀNG" in t for t in texts(tg))


def test_failed_purchase_sends_nothing(session, tg):
    uid, pid = seed(session, balance=0, price=5000, stock=("a|1",))
    with pytest.raises(Exception):
        purchase(session, uid, pid, 1)
    assert tg == []


def test_telegram_failure_does_not_break_purchase(session, monkeypatch):
    monkeypatch.setenv("TELEGRAM_TOKEN", TOKEN)
    monkeypatch.setenv("TELEGRAM_CHAT_ID", CHAT)
    monkeypatch.setattr(httpx, "post", lambda *a, **k: (_ for _ in ()).throw(httpx.ConnectError("down")))
    uid, pid = seed(session, balance=100000, price=5000, stock=("a|1",))  # kho cạn -> có gửi thông báo
    order = purchase(session, uid, pid, 1)
    session.expire_all()
    assert order.id and session.get(User, uid).balance == 95000
