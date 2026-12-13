from datetime import datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import AgentRiskSignal, Order, Transaction, User


def run_risk_scanner(session: Session, run_id: int) -> dict:
    cutoff = datetime.utcnow() - timedelta(hours=24)
    users = session.scalars(select(User).where(User.is_active == True)).all()
    created = 0
    for user in users:
        reasons = []
        score = 0
        topups = session.execute(
            select(func.coalesce(func.count(Transaction.id), 0), func.coalesce(func.sum(Transaction.amount), 0))
            .where(Transaction.user_id == user.id, Transaction.type == "topup", Transaction.created_at >= cutoff)
        ).one()
        topup_count, topup_total = int(topups[0]), int(topups[1])
        if topup_count >= 10:
            score += 35
            reasons.append("Nạp tiền dồn dập trong 24 giờ")
        if topup_total >= 10_000_000:
            score += 25
            reasons.append("Tổng nạp 24 giờ cao")
        order_count = session.scalar(
            select(func.count()).select_from(Order)
            .where(Order.user_id == user.id, Order.created_at >= cutoff)
        ) or 0
        if order_count >= 20:
            score += 30
            reasons.append("Tạo nhiều đơn trong 24 giờ")
        if (datetime.utcnow() - user.created_at).days <= 1:
            score += 10
            reasons.append("Tài khoản mới")
        if score < 20:
            continue
        existing = session.scalar(
            select(AgentRiskSignal.id).where(
                AgentRiskSignal.user_id == user.id,
                AgentRiskSignal.status == "open",
                AgentRiskSignal.risk_score >= score,
            )
        )
        if existing:
            continue
        session.add(AgentRiskSignal(run_id=run_id, user_id=user.id, risk_score=min(score, 100), reasons_json=reasons, status="open"))
        created += 1
    session.commit()
    return {"open_signals_created": created, "users_scanned": len(users)}
