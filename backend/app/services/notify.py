import logging

import httpx

from app.config import get_settings

log = logging.getLogger("notify")
LARGE_ORDER_VND = 1_000_000
TIMEOUT_SECONDS = 3.0


def vnd(amount: int) -> str:
    """50000 -> '50.000đ'"""
    return f"{amount:,}".replace(",", ".") + "đ"


def send_telegram(text: str) -> None:
    """Gửi tin về nhóm Telegram của chủ shop. Không bao giờ ném lỗi: Telegram hỏng không được làm hỏng đơn hàng.
    Chưa cấu hình token thì bỏ qua. Không ghi token vào log (token nằm trong URL)."""
    s = get_settings()
    if not s.telegram_token or not s.telegram_chat_id:
        return
    try:
        r = httpx.post(
            f"https://api.telegram.org/bot{s.telegram_token}/sendMessage",
            json={"chat_id": s.telegram_chat_id, "text": text},
            timeout=TIMEOUT_SECONDS,
        )
        if r.status_code != 200:
            log.warning("telegram trả về HTTP %s", r.status_code)
    except Exception as e:  # noqa: BLE001 - nuốt mọi lỗi, chỉ ghi tên lỗi (message có thể chứa URL kèm token)
        log.warning("gửi telegram thất bại: %s", type(e).__name__)
