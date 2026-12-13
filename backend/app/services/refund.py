from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Order, ProductStock, Transaction, User


class RefundError(Exception):
    pass


class StockNotFound(RefundError):
    pass


class NotSold(RefundError):
    pass


class AlreadyRefunded(RefundError):
    pass


def refund_dead(session: Session, stock_id: int) -> int:
    """Đánh dấu một tài khoản đã bán là die và hoàn đúng số tiền khách đã trả. Trả về số tiền hoàn."""
    session.commit()
    try:
        stock = session.execute(
            select(ProductStock).where(ProductStock.id == stock_id).execution_options(populate_existing=True)
        ).scalar_one_or_none()
        if stock is None:
            raise StockNotFound(stock_id)
        if stock.status == "dead":
            raise AlreadyRefunded(stock_id)
        if stock.status != "sold" or stock.order_id is None:
            raise NotSold(stock_id)
        order = session.get(Order, stock.order_id)
        # Khóa theo cùng thứ tự với purchase: users trước, product_stocks sau
        user = session.execute(
            select(User).where(User.id == order.user_id).with_for_update().execution_options(populate_existing=True)
        ).scalar_one()
        stock = session.execute(
            select(ProductStock).where(ProductStock.id == stock_id).with_for_update().execution_options(populate_existing=True)
        ).scalar_one()
        if stock.status == "dead":  # có người hoàn trước trong lúc mình chờ khóa
            raise AlreadyRefunded(stock_id)
        amount = order.total // order.quantity  # giá khách đã trả, không phải giá hiện tại
        user.balance += amount
        stock.status = "dead"
        session.add(Transaction(user_id=user.id, type="refund", amount=amount, balance_after=user.balance))
        session.commit()
        return amount
    except Exception:
        session.rollback()
        raise
