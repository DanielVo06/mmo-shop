import logging

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Order, Product, ProductStock, Transaction, User
from app.services.notify import LARGE_ORDER_VND, send_telegram, vnd
from app.services.stats import LOW_STOCK_THRESHOLD

log = logging.getLogger("purchase")

MAX_QUANTITY = 1000


class PurchaseError(Exception):
    pass


class InvalidQuantity(PurchaseError):
    pass


class InsufficientBalance(PurchaseError):
    pass


class OutOfStock(PurchaseError):
    pass


class ProductNotFound(PurchaseError):
    pass


def purchase(session: Session, user_id: int, product_id: int, quantity: int) -> Order:
    """Mua `quantity` tài khoản trong một DB transaction. Thứ tự khóa luôn là users rồi product_stocks."""
    if isinstance(quantity, bool) or not isinstance(quantity, int) or not 1 <= quantity <= MAX_QUANTITY:
        raise InvalidQuantity(f"Số lượng phải từ 1 đến {MAX_QUANTITY}")
    session.commit()  # kết thúc transaction đọc cũ (nếu có) để transaction mua hàng bắt đầu sạch
    try:
        # populate_existing: ép lấy số dư mới nhất dù session đã giữ bản cũ của user trong bộ nhớ
        user = session.execute(
            select(User).where(User.id == user_id).with_for_update().execution_options(populate_existing=True)
        ).scalar_one()
        product = session.execute(
            select(Product).where(Product.id == product_id).execution_options(populate_existing=True)
        ).scalar_one_or_none()
        if product is None:
            raise ProductNotFound(product_id)
        total = product.price * quantity
        if user.balance < total:
            raise InsufficientBalance(f"Cần {total}, hiện có {user.balance}")
        stocks = session.execute(
            select(ProductStock)
            .where(ProductStock.product_id == product_id, ProductStock.status == "available")
            .order_by(ProductStock.id)
            .limit(quantity)
            .with_for_update()
            .execution_options(populate_existing=True)
        ).scalars().all()
        if len(stocks) < quantity:
            raise OutOfStock(f"Chỉ còn {len(stocks)}")
        user.balance -= total
        order = Order(user_id=user_id, product_id=product_id, quantity=quantity, total=total)
        session.add(order)
        session.flush()
        for stock in stocks:
            stock.status = "sold"
            stock.order_id = order.id
        session.add(Transaction(user_id=user_id, type="purchase", amount=-total, balance_after=user.balance))
        session.commit()
    except Exception:
        session.rollback()
        raise
    _notify_after_purchase(session, order, user, product)  # chỉ gửi sau khi đã COMMIT; lỗi ở đây không ảnh hưởng đơn
    return order


def _notify_after_purchase(session: Session, order: Order, user: User, product: Product) -> None:
    try:
        if order.total >= LARGE_ORDER_VND:
            send_telegram(f"🛒 Đơn lớn #{order.id}\n{user.email} mua {order.quantity} × {product.name}\nTổng {vnd(order.total)}")
        remaining = session.scalar(
            select(func.count()).select_from(ProductStock)
            .where(ProductStock.product_id == product.id, ProductStock.status == "available")
        )
        if remaining == 0:
            send_telegram(f"⚠️ HẾT HÀNG: {product.name}")
        elif remaining <= LOW_STOCK_THRESHOLD:
            send_telegram(f"⚠️ Sắp hết hàng: {product.name}\nCòn {remaining}")
    except Exception:  # noqa: BLE001
        log.exception("không gửi được thông báo sau khi mua hàng")


def get_order_accounts(session: Session, order_id: int) -> list[str]:
    return list(session.scalars(
        select(ProductStock.account_data).where(ProductStock.order_id == order_id).order_by(ProductStock.id)
    ))
