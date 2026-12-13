from datetime import datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import AIAlert, AgentLog, Order, Transaction, User


def run_user_scanner_agent(session: Session) -> dict:
    log = AgentLog(agent_name="user_scanner_agent", status="running")
    session.add(log)
    session.flush()
    cutoff = datetime.utcnow() - timedelta(hours=24)
    users = session.scalars(select(User).where(User.is_active == True)).all()
    alerts_created = 0
    findings = []

    for user in users:
        topup_count, topup_total = session.execute(
            select(
                func.coalesce(func.count(Transaction.id), 0),
                func.coalesce(func.sum(Transaction.amount), 0),
            ).where(
                Transaction.user_id == user.id,
                Transaction.type == "topup",
                Transaction.created_at >= cutoff,
            )
        ).one()
        topup_count = int(topup_count)
        topup_total = int(topup_total)
        order_count = session.scalar(
            select(func.count()).select_from(Order).where(
                Order.user_id == user.id,
                Order.created_at >= cutoff,
            )
        ) or 0
        purchase_total = session.scalar(
            select(func.coalesce(func.sum(Order.total), 0)).where(
                Order.user_id == user.id,
                Order.created_at >= cutoff,
            )
        ) or 0

        score = 0
        reasons = []
        if topup_count >= 10:
            score += 35
            reasons.append("Nạp tiền dồn dập trong 24 giờ")
        if topup_total >= 10_000_000:
            score += 25
            reasons.append("Tổng nạp 24 giờ trên 10 triệu")
        if order_count >= 20:
            score += 30
            reasons.append("Tạo 20 đơn hoặc hơn trong 24 giờ")
        if (datetime.utcnow() - user.created_at).days <= 1:
            score += 10
            reasons.append("Tài khoản mới")
        if topup_total + int(purchase_total) >= 5_000_000:
            score += 15
            reasons.append("Khách VIP/thân thiết với giao dịch giá trị cao")

        score = min(score, 100)
        if score == 0:
            continue
        level = "high" if score >= 70 else "medium" if score >= 40 else "low"
        existing = session.scalar(
            select(AIAlert.id).where(
                AIAlert.agent_name == "user_scanner_agent",
                AIAlert.alert_type == "risk_user",
                AIAlert.subject_type == "user",
                AIAlert.subject_id == user.id,
                AIAlert.status == "open",
            )
        )
        if not existing:
            session.add(AIAlert(
                agent_name="user_scanner_agent",
                alert_type="risk_user",
                severity=level,
                subject_type="user",
                subject_id=user.id,
                title=f"{level.upper()} risk · {user.email}",
                message="; ".join(reasons),
                payload_json={"risk_score": score, "level": level, "reasons": reasons, "topup_count": topup_count, "topup_total": topup_total, "order_count": order_count},
                status="open",
            ))
            alerts_created += 1
        findings.append({"user_id": user.id, "email": user.email, "risk_score": score, "level": level, "reasons": reasons})

    log.status = "success"
    log.finished_at = datetime.utcnow()
    log.scanned_count = len(users)
    log.summary = f"Quét {len(users)} người dùng, tạo {alerts_created} cảnh báo rủi ro mới."
    log.details_json = {"alerts_created": alerts_created, "findings": findings[:100]}
    session.commit()
    return {"scanned": len(users), "alerts_created": alerts_created, "findings": findings[:100]}
