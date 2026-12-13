from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_session
from app.models import Category, Product, Transaction, User
from app.security import require_admin
from app.services.refund import AlreadyRefunded, NotSold, StockNotFound, refund_dead, refund_dead_lines
from app.stock_parser import parse_stock_lines
from app.services.notify import send_telegram, vnd
from app.services.stats import daily_stats, dashboard
from app.services.users import NegativeBalance, UserNotFound, adjust_balance
from app.services.stock import import_stock

router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_admin)])


class CategoryIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)


class ProductIn(BaseModel):
    category_id: int
    name: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=500)
    price: int = Field(gt=0)


class StockIn(BaseModel):
    text: str


@router.post("/categories", status_code=201)
def create_category(body: CategoryIn, session: Session = Depends(get_session)) -> dict:
    cat = Category(name=body.name)
    session.add(cat)
    session.commit()
    return {"id": cat.id, "name": cat.name}


@router.post("/products", status_code=201)
def create_product(body: ProductIn, session: Session = Depends(get_session)) -> dict:
    if session.get(Category, body.category_id) is None:
        raise HTTPException(404, "Danh mục không tồn tại")
    product = Product(**body.model_dump())
    session.add(product)
    session.commit()
    return {"id": product.id, "name": product.name, "price": product.price}


@router.post("/products/{product_id}/stock")
def add_stock(product_id: int, body: StockIn, session: Session = Depends(get_session)) -> dict:
    if session.get(Product, product_id) is None:
        raise HTTPException(404, "Sản phẩm không tồn tại")
    result = import_stock(session, product_id, body.text)
    return {"added": result.added, "skipped_duplicate": result.skipped_duplicate}


@router.get("/dashboard")
def get_dashboard(session: Session = Depends(get_session)) -> dict:
    return dashboard(session)


@router.post("/stock/{stock_id}/dead")
def mark_dead(stock_id: int, session: Session = Depends(get_session)) -> dict:
    try:
        return {"refunded": refund_dead(session, stock_id)}
    except StockNotFound:
        raise HTTPException(404, "Dòng kho không tồn tại")
    except NotSold:
        raise HTTPException(409, "Tài khoản này chưa được bán")
    except AlreadyRefunded:
        raise HTTPException(409, "Tài khoản này đã hoàn tiền rồi")


MAX_BULK_LINES = 500


@router.get("/categories")
def list_categories(session: Session = Depends(get_session)) -> list[dict]:
    return [{"id": c.id, "name": c.name} for c in session.scalars(select(Category).order_by(Category.id))]


@router.post("/stock/dead-bulk")
def mark_dead_bulk(body: StockIn, session: Session = Depends(get_session)) -> dict:
    if len(parse_stock_lines(body.text)) > MAX_BULK_LINES:
        raise HTTPException(422, f"Tối đa {MAX_BULK_LINES} dòng mỗi lần")
    return {"results": refund_dead_lines(session, body.text)}


MAX_ADJUST = 100_000_000


class AdjustIn(BaseModel):
    amount: int = Field(ge=-MAX_ADJUST, le=MAX_ADJUST)
    note: str = Field(min_length=1, max_length=255)

    @field_validator("amount")
    @classmethod
    def non_zero(cls, v: int) -> int:
        if v == 0:
            raise ValueError("Số tiền phải khác 0")
        return v

    @field_validator("note")
    @classmethod
    def note_not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Cần ghi lý do")
        return v.strip()


class ActiveIn(BaseModel):
    active: bool


def user_row(u: User) -> dict:
    return {"id": u.id, "email": u.email, "balance": u.balance, "role": u.role, "is_active": bool(u.is_active), "created_at": u.created_at.isoformat()}


@router.get("/users")
def list_users(q: str = "", limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0), session: Session = Depends(get_session)) -> list[dict]:
    stmt = select(User).order_by(User.id.desc()).limit(limit).offset(offset)
    if q.strip():
        stmt = stmt.where(User.email.contains(q.strip(), autoescape=True))
    return [user_row(u) for u in session.scalars(stmt)]


@router.get("/users/{user_id}")
def user_detail(user_id: int, session: Session = Depends(get_session)) -> dict:
    user = session.get(User, user_id)
    if user is None:
        raise HTTPException(404, "Không có người dùng này")
    txs = session.scalars(select(Transaction).where(Transaction.user_id == user_id).order_by(Transaction.id.desc()).limit(100)).all()
    return {
        "user": user_row(user),
        "transactions": [{"id": t.id, "type": t.type, "amount": t.amount, "balance_after": t.balance_after, "note": t.note, "created_at": t.created_at.isoformat()} for t in txs],
    }


@router.post("/users/{user_id}/adjust")
def adjust_user(user_id: int, body: AdjustIn, admin: User = Depends(require_admin), session: Session = Depends(get_session)) -> dict:
    try:
        balance = adjust_balance(session, user_id, body.amount, body.note)
    except UserNotFound:
        raise HTTPException(404, "Không có người dùng này")
    except NegativeBalance:
        raise HTTPException(409, "Số dư không đủ để trừ")
    target = session.get(User, user_id)
    send_telegram(f"🔧 Điều chỉnh số dư thủ công\nAdmin: {admin.email}\nKhách: {target.email}\n{'+' if body.amount > 0 else '-'}{vnd(abs(body.amount))} → số dư {vnd(balance)}\nLý do: {body.note}")
    return {"balance": balance}


@router.post("/users/{user_id}/active")
def set_active(user_id: int, body: ActiveIn, admin: User = Depends(require_admin), session: Session = Depends(get_session)) -> dict:
    if user_id == admin.id:
        raise HTTPException(409, "Không thể tự khóa chính mình")
    user = session.get(User, user_id)
    if user is None:
        raise HTTPException(404, "Không có người dùng này")
    user.is_active = body.active
    session.commit()
    return {"is_active": body.active}


@router.get("/stats")
def stats(days: int = Query(30, ge=1, le=365), session: Session = Depends(get_session)) -> list[dict]:
    return daily_stats(session, days)
