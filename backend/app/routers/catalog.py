from fastapi import APIRouter, Depends
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.db import get_session
from app.models import Category, Product, ProductStock

router = APIRouter(tags=["catalog"])


@router.get("/products")
def list_products(session: Session = Depends(get_session)) -> list[dict]:
    in_stock = func.coalesce(func.sum(case((ProductStock.status == "available", 1), else_=0)), 0)
    sold = func.coalesce(func.sum(case((ProductStock.status == "sold", 1), else_=0)), 0)
    rows = session.execute(
        select(Category.id, Category.name, Product.id, Product.name, Product.description, Product.price, in_stock, sold)
        .join(Product, Product.category_id == Category.id)
        .outerjoin(ProductStock, ProductStock.product_id == Product.id)
        .group_by(Category.id, Category.name, Product.id, Product.name, Product.description, Product.price)
        .order_by(Category.id, Product.id)
    ).all()
    categories: dict[int, dict] = {}
    for cid, cname, pid, pname, desc, price, n_stock, n_sold in rows:
        cat = categories.setdefault(cid, {"id": cid, "name": cname, "products": []})
        cat["products"].append(
            {"id": pid, "name": pname, "description": desc, "price": int(price), "in_stock": int(n_stock), "sold": int(n_sold)}
        )
    return list(categories.values())
