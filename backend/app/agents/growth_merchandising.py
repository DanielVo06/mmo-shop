from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.agents.runner import action_key
from app.models import AgentAction, Order, Product


def run_growth_merchandising(session: Session, run_id: int) -> dict:
    rows = session.execute(
        select(Product.id, Product.name, func.coalesce(func.count(Order.id), 0))
        .join(Order, Order.product_id == Product.id)
        .group_by(Product.id, Product.name)
        .order_by(func.count(Order.id).desc())
        .limit(5)
    ).all()
    created = 0
    for product_id, product_name, order_count in rows:
        key = action_key("growth_merchandising", "upsell_draft", "product", int(product_id))
        if session.scalar(select(AgentAction.id).where(AgentAction.idempotency_key == key)):
            continue
        session.add(AgentAction(
            run_id=run_id,
            agent_name="growth_merchandising",
            action_type="upsell_draft",
            subject_type="product",
            subject_id=int(product_id),
            payload_json={"product_name": product_name, "orders": int(order_count), "suggestion": "Gợi ý combo hoặc upsell sau khi khách mua sản phẩm này"},
            status="draft",
            idempotency_key=key,
        ))
        created += 1
    session.commit()
    return {"top_products": len(rows), "draft_actions": created}
