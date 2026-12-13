from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.agents.provider import complete
from app.agents.runner import action_key
from app.models import AgentAction, Product, ProductStock

LOW_STOCK_THRESHOLD = 5


async def run_product_updater(session: Session, run_id: int) -> dict:
    low_stock = session.execute(
        select(Product.id, Product.name, Product.description, Product.price, func.count(ProductStock.id))
        .join(ProductStock, ProductStock.product_id == Product.id)
        .where(ProductStock.status == "available")
        .group_by(Product.id, Product.name, Product.description, Product.price)
        .having(func.count(ProductStock.id) <= LOW_STOCK_THRESHOLD)
    ).all()

    all_products = session.scalars(select(Product).order_by(Product.id)).all()
    created = 0
    for product in all_products:
        available = session.scalar(
            select(func.count()).select_from(ProductStock)
            .where(ProductStock.product_id == product.id, ProductStock.status == "available")
        ) or 0
        if available > LOW_STOCK_THRESHOLD:
            continue
        key = action_key("product_updater", "stock_guard", "product", product.id)
        if session.scalar(select(AgentAction.id).where(AgentAction.idempotency_key == key)):
            continue
        session.add(AgentAction(
            run_id=run_id,
            agent_name="product_updater",
            action_type="stock_guard",
            subject_type="product",
            subject_id=product.id,
            payload_json={"product_name": product.name, "available": available, "threshold": LOW_STOCK_THRESHOLD, "suggestion": "Nạp thêm kho hoặc tạm dừng sản phẩm"},
            status="draft",
            idempotency_key=key,
        ))
        created += 1

    ai_text = await complete(
        "Cho từng sản phẩm, tạo mô tả SEO ngắn bằng tiếng Việt hoặc trả chuỗi rỗng.",
        "Bạn là chuyên gia merchandising MMO. Không bịa giá hoặc sản phẩm.",
    ) if all_products else ""

    session.commit()
    return {"low_stock": len(low_stock), "draft_actions": created, "llm_result": bool(ai_text)}
