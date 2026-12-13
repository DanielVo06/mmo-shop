import re

import httpx
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import Category, Product, ProductStock


def parse_price(query: str) -> int | None:
    match = re.search(r"(?:dưới|duoi|under|<)\s*(\d+(?:[.,]\d+)?)\s*(k|ngàn|nghin|nghìn|tr|triệu)?", query.lower())
    if not match:
        return None
    value = float(match.group(1).replace(",", "."))
    unit = match.group(2)
    return int(value * (1_000 if unit in {"k", "ngàn", "nghin", "nghìn"} else 1_000_000 if unit in {"tr", "triệu"} else 1))


async def llm_enrich(query: str, candidates: list[dict]) -> str:
    settings = get_settings()
    if not settings.llm_api_key:
        return ""
    try:
        async with httpx.AsyncClient(timeout=float(getattr(settings, "ai_timeout_seconds", 8))) as client:
            response = await client.post(
                f"{settings.llm_base_url.rstrip('/')}/chat/completions",
                headers={"Authorization": f"Bearer {settings.llm_api_key}", "Content-Type": "application/json"},
                json={
                    "model": settings.llm_model,
                    "messages": [
                        {"role": "system", "content": "Bạn tư vấn mua hàng MMO bằng tiếng Việt. Chỉ gợi ý sản phẩm trong danh sách. Không bịa tồn kho."},
                        {"role": "user", "content": f"Nhu cầu: {query}\nSản phẩm có sẵn: {candidates[:10]}"},
                    ],
                    "temperature": 0.2,
                },
            )
            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"].strip()
    except Exception:
        return ""


async def recommend_products(session: Session, query: str) -> dict:
    normalized = query.lower()
    max_price = parse_price(normalized)
    rows = session.execute(
        select(Category.name, Product.id, Product.name, Product.description, Product.price)
        .join(Category, Category.id == Product.category_id)
        .order_by(Product.price)
    ).all()
    stop_words = {"tìm", "muốn", "mua", "cho", "có", "đang", "một", "của", "với", "giá", "dưới"}
    keywords = [w for w in re.findall(r"[a-zA-ZÀ-ỹ0-9]+", normalized) if len(w) >= 2 and w not in stop_words]
    results = []
    for category_name, product_id, name, description, price in rows:
        if max_price is not None and price > max_price:
            continue
        available = session.scalar(
            select(func.count()).select_from(ProductStock).where(
                ProductStock.product_id == product_id,
                ProductStock.status == "available",
            )
        ) or 0
        if available <= 0:
            continue
        haystack = f"{category_name} {name} {description}".lower()
        score = sum(3 for word in keywords if word in haystack)
        if any(word in normalized for word in ("rẻ", "bình dân", "tiết kiệm")):
            score += max(0, 100_000 - price) // 10000
        results.append({
            "id": product_id,
            "name": name,
            "description": description,
            "price": int(price),
            "in_stock": int(available),
            "match_score": int(score),
            "reason": ("Phù hợp nhu cầu " + ", ".join(keywords[:4])) if score else "Sản phẩm còn kho, phù hợp lựa chọn thay thế",
        })
    results.sort(key=lambda item: (-item["match_score"], item["price"]))
    top = results[:10]
    llm_summary = await llm_enrich(query, top)
    return {"query": query, "max_price": max_price, "results": top, "mode": "llm" if llm_summary else "rule", "llm_summary": llm_summary or None}
