from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_session
from app.limiter import BUY_LIMIT, limiter, user_or_ip
from app.models import Order, Product, ProductStock, Transaction, User
from app.security import get_current_user
from app.services.purchase import (
    MAX_QUANTITY, InsufficientBalance, InvalidQuantity, OutOfStock, ProductNotFound, get_order_accounts, purchase,
)

router = APIRouter(tags=["orders"])


class BuyIn(BaseModel):
    product_id: int
    quantity: int = Field(ge=1, le=MAX_QUANTITY)


@router.post("/buy")
@limiter.limit(BUY_LIMIT, key_func=user_or_ip)
def buy(request: Request, body: BuyIn, user: User = Depends(get_current_user), session: Session = Depends(get_session)) -> dict:
    try:
        order = purchase(session, user.id, body.product_id, body.quantity)
    except ProductNotFound:
        raise HTTPException(404, "Sản phẩm không tồn tại")
    except InsufficientBalance:
        raise HTTPException(402, "Không đủ số dư")
    except OutOfStock:
        raise HTTPException(409, "Không đủ hàng trong kho")
    except InvalidQuantity as e:
        raise HTTPException(422, str(e))
    return {"order_id": order.id, "accounts": get_order_accounts(session, order.id)}


@router.get("/orders")
def my_orders(user: User = Depends(get_current_user), session: Session = Depends(get_session)) -> list[dict]:
    orders = session.scalars(select(Order).where(Order.user_id == user.id).order_by(Order.id.desc())).all()
    accounts: dict[int, list[str]] = {o.id: [] for o in orders}
    if orders:
        rows = session.execute(
            select(ProductStock.order_id, ProductStock.account_data)
            .where(ProductStock.order_id.in_(accounts)).order_by(ProductStock.id)
        )
        for order_id, data in rows:
            accounts[order_id].append(data)
    names = dict(session.execute(select(Product.id, Product.name).where(Product.id.in_({o.product_id for o in orders}))).all()) if orders else {}
    return [
        {"id": o.id, "product_id": o.product_id, "product_name": names.get(o.product_id, ""), "quantity": o.quantity, "total": o.total,
         "created_at": o.created_at.isoformat(), "accounts": accounts[o.id]}
        for o in orders
    ]


@router.get("/me/transactions")
def my_transactions(user: User = Depends(get_current_user), session: Session = Depends(get_session)) -> list[dict]:
    rows = session.scalars(
        select(Transaction).where(Transaction.user_id == user.id).order_by(Transaction.id.desc()).limit(100)
    ).all()
    return [
        {"id": t.id, "type": t.type, "amount": t.amount, "balance_after": t.balance_after, "note": t.note, "created_at": t.created_at.isoformat()}
        for t in rows
    ]
