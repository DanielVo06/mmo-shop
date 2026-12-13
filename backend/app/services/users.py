from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Transaction, User


class UserNotFound(Exception):
    pass


class NegativeBalance(Exception):
    pass


def adjust_balance(session: Session, user_id: int, amount: int, note: str) -> int:
    """Cộng (amount > 0) hoặc trừ (amount < 0) tiền thủ công, có ghi giao dịch. Trả về số dư mới."""
    session.commit()
    try:
        user = session.execute(
            select(User).where(User.id == user_id).with_for_update().execution_options(populate_existing=True)
        ).scalar_one_or_none()
        if user is None:
            raise UserNotFound(user_id)
        if user.balance + amount < 0:
            raise NegativeBalance(user.balance)
        user.balance += amount
        session.add(Transaction(user_id=user_id, type="adjust", amount=amount, balance_after=user.balance, note=note))
        session.commit()
        return user.balance
    except Exception:
        session.rollback()
        raise
