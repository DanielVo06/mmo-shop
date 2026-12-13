from datetime import datetime, time, timedelta, timezone

from sqlalchemy import case, func, literal_column, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import Product, ProductStock, Transaction, User

LOW_STOCK_THRESHOLD = 5


def shop_day_start(now_utc: datetime | None = None) -> datetime:
    """Thời điểm 00:00 hôm nay theo giờ cửa hàng, đổi sang UTC (naive) để so với created_at."""
    now_utc = now_utc or datetime.now(timezone.utc).replace(tzinfo=None)
    offset = timedelta(hours=get_settings().shop_utc_offset_hours)
    local = now_utc + offset
    return local.replace(hour=0, minute=0, second=0, microsecond=0) - offset


def dashboard(session: Session, now_utc: datetime | None = None) -> dict:
    session.commit()  # đọc số liệu mới nhất
    start = shop_day_start(now_utc)
    # Doanh thu ròng hôm nay = tiền bán - tiền hoàn (giao dịch mua là số âm, hoàn là số dương)
    net = session.scalar(
        select(func.coalesce(func.sum(Transaction.amount), 0))
        .where(Transaction.type.in_(("purchase", "refund")), Transaction.created_at >= start)
    )
    balances = session.scalar(select(func.coalesce(func.sum(User.balance), 0)).where(User.role == "user"))
    in_stock = func.coalesce(func.sum(case((ProductStock.status == "available", 1), else_=0)), 0)
    low = session.execute(
        select(Product.id, Product.name, in_stock.label("in_stock"))
        .outerjoin(ProductStock, ProductStock.product_id == Product.id)
        .group_by(Product.id, Product.name)
        .having(in_stock <= LOW_STOCK_THRESHOLD)
        .order_by(in_stock, Product.id)
    ).all()
    return {
        "revenue_today": -int(net),
        "total_user_balance": int(balances),
        "low_stock": [{"product_id": pid, "name": name, "in_stock": int(n)} for pid, name, n in low],
    }


def daily_stats(session: Session, days: int, now_utc: datetime | None = None) -> list[dict]:
    """Thống kê `days` ngày gần nhất (tính theo giờ cửa hàng), đủ mọi ngày kể cả ngày không có giao dịch."""
    session.commit()
    off = int(get_settings().shop_utc_offset_hours)
    now_utc = now_utc or datetime.now(timezone.utc).replace(tzinfo=None)
    first_day = (now_utc + timedelta(hours=off)).date() - timedelta(days=days - 1)
    start_utc = datetime.combine(first_day, time.min) - timedelta(hours=off)
    day = func.date(func.date_add(Transaction.created_at, literal_column(f"INTERVAL {off} HOUR")))
    rows = session.execute(
        select(day, Transaction.type, func.sum(Transaction.amount), func.count())
        .where(Transaction.type.in_(("purchase", "refund", "topup")), Transaction.created_at >= start_utc)
        .group_by(day, Transaction.type)
    ).all()
    out = {
        (first_day + timedelta(days=i)).isoformat(): {"date": (first_day + timedelta(days=i)).isoformat(), "orders": 0, "sales": 0, "refunds": 0, "net": 0, "topups": 0}
        for i in range(days)
    }
    for d, type_, total, count in rows:
        row = out.get(str(d))
        if row is None:
            continue
        if type_ == "purchase":
            row["orders"], row["sales"] = int(count), -int(total)
        elif type_ == "refund":
            row["refunds"] = int(total)
        else:
            row["topups"] = int(total)
    for row in out.values():
        row["net"] = row["sales"] - row["refunds"]
    return list(out.values())
