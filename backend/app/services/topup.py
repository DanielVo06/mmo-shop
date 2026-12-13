import logging
import re
from typing import Literal

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Transaction, User
from app.services.notify import send_telegram, vnd

log = logging.getLogger("topup")
TopupResult = Literal["credited", "duplicate", "ignored"]
MEMO_RE = re.compile(r"(?<![A-Za-z])NAP(\d+)", re.IGNORECASE)
MAX_USER_ID = 2**31 - 1


def parse_memo(content: str) -> int | None:
    """Lấy user_id từ nội dung chuyển khoản dạng NAP<id> (ví dụ NAP1024). Không khớp thì trả None."""
    m = MEMO_RE.search(content or "")
    if m is None:
        return None
    user_id = int(m.group(1))
    return user_id if 0 < user_id <= MAX_USER_ID else None


def _alert_unmatched(bank_ref: str, amount: int, content: str) -> None:
    if amount > 0:  # tiền thật đã vào tài khoản nhưng không biết cộng cho ai: admin phải xử lý tay
        send_telegram(
            f"⚠️ Nhận tiền KHÔNG khớp mã nạp\nSố tiền: {vnd(amount)}\nNội dung: {(content or '')[:200]}\n"
            f"Mã GD: {bank_ref}\nCần xử lý thủ công."
        )


def apply_topup(session: Session, bank_ref: str, amount: int, content: str) -> TopupResult:
    """Cộng tiền cho user theo mã trong nội dung chuyển khoản. `bank_ref` là mã giao dịch duy nhất của ngân hàng."""
    user_id = parse_memo(content)
    if user_id is None or amount <= 0:
        log.warning("topup ignored (no memo/amount): ref=%s amount=%s content=%r", bank_ref, amount, content)
        _alert_unmatched(bank_ref, amount, content)
        return "ignored"
    session.commit()  # bắt đầu transaction sạch
    try:
        user = session.execute(
            select(User).where(User.id == user_id).with_for_update().execution_options(populate_existing=True)
        ).scalar_one_or_none()
        if user is None:
            session.rollback()
            log.warning("topup ignored (unknown user): ref=%s amount=%s content=%r", bank_ref, amount, content)
            _alert_unmatched(bank_ref, amount, content)
            return "ignored"
        user.balance += amount
        session.add(Transaction(user_id=user_id, type="topup", amount=amount, balance_after=user.balance, ref=bank_ref))
        session.flush()  # ref UNIQUE: giao dịch ngân hàng đã xử lý rồi thì dừng ở đây
        session.commit()
    except IntegrityError:
        session.rollback()
        return "duplicate"
    except Exception:
        session.rollback()
        raise
    send_telegram(f"💰 Nạp tiền thành công\n{user.email} (ID {user.id})\n+{vnd(amount)} → số dư {vnd(user.balance)}")
    return "credited"
