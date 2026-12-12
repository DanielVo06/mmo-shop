from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.db import get_session
from app.models import Category, Product
from app.security import require_admin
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
