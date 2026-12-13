from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import AIAlert, AgentLog, Product, ProductStock

LOW_STOCK_THRESHOLD = 5


def run_product_agent(session: Session) -> dict:
    log = AgentLog(agent_name="product_agent", status="running")
    session.add(log)
    session.flush()
    products = session.scalars(select(Product).order_by(Product.id)).all()
    alerts_created = 0
    details = []
    for product in products:
        available = session.scalar(
            select(func.count()).select_from(ProductStock).where(
                ProductStock.product_id == product.id,
                ProductStock.status == "available",
            )
        ) or 0
        alert_type = None
        severity = "info"
        title = ""
        message = ""
        if available == 0:
            alert_type = "out_of_stock"
            severity = "high"
            title = f"Hết hàng: {product.name}"
            message = "Sản phẩm đã hết kho khả dụng. Cần nhập thêm hàng trước khi khách mua."
        elif available <= LOW_STOCK_THRESHOLD:
            alert_type = "low_stock"
            severity = "medium"
            title = f"Sắp hết: {product.name}"
            message = f"Còn {available} tài khoản. Nên nhập thêm hoặc theo dõi liên tục."
        elif not product.description.strip():
            alert_type = "description_missing"
            severity = "low"
            title = f"Thiếu mô tả: {product.name}"
            message = "Thêm mô tả ngắn, lợi ích nổi bật và nhãn HOT/Sắp hết để tối ưu chuyển đổi."

        if alert_type:
            existing = session.scalar(
                select(AIAlert.id).where(
                    AIAlert.agent_name == "product_agent",
                    AIAlert.alert_type == alert_type,
                    AIAlert.subject_type == "product",
                    AIAlert.subject_id == product.id,
                    AIAlert.status == "open",
                )
            )
            if not existing:
                session.add(AIAlert(
                    agent_name="product_agent",
                    alert_type=alert_type,
                    severity=severity,
                    subject_type="product",
                    subject_id=product.id,
                    title=title,
                    message=message,
                    payload_json={"available": available, "product_name": product.name, "description": product.description},
                    status="open",
                ))
                alerts_created += 1
            details.append({"product_id": product.id, "name": product.name, "available": available, "type": alert_type})

    log.status = "success"
    log.finished_at = datetime.utcnow()
    log.scanned_count = len(products)
    log.summary = f"Quét {len(products)} sản phẩm, tạo {alerts_created} cảnh báo mới."
    log.details_json = {"alerts_created": alerts_created, "findings": details[:100]}
    session.commit()
    return {"scanned": len(products), "alerts_created": alerts_created, "details": details[:100]}
