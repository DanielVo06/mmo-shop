from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_session
from app.models import Category, Product
from app.security import require_admin
from app.services.refund import AlreadyRefunded, NotSold, StockNotFound, refund_dead, refund_dead_lines
from app.stock_parser import parse_stock_lines
from app.services.stats import dashboard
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
