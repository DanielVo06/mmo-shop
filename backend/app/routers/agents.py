import re
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.agents.growth_merchandising import run_growth_merchandising
from app.agents.product_updater import run_product_updater
from app.agents.risk_scanner import run_risk_scanner
from app.agents.runner import AGENT_NAMES, ensure_config, fail_run, finish_run, is_enabled, start_run
from app.agents.support_triage import triage_text
from app.db import get_session
from app.models import AgentAction, AgentConfig, AgentRiskSignal, AgentRun, Category, Product, ProductStock, User
from app.security import require_admin

router = APIRouter(tags=["agents"])


class AgentToggle(BaseModel):
    enabled: bool
    auto_apply: bool = False
    pause_minutes: int = Field(default=0, ge=0, le=10080)


class TriageIn(BaseModel):
    text: str = Field(min_length=2, max_length=2000)
    order_id: int | None = None


@router.get("/ai/search")
def ai_smart_search(q: str = Query(min_length=1, max_length=200), session: Session = Depends(get_session)) -> dict:
    normalized = q.lower()
    max_price = None
    match = re.search(r"(?:dưới|under|<)\s*([0-9]+(?:[.,][0-9]+)?)(k|ngàn|nghìn|tr|triệu)?", normalized)
    if match:
        amount = float(match.group(1).replace(",", "."))
        unit = match.group(2)
        max_price = int(amount * (1_000 if unit in {"k", "ngàn", "nghìn"} else 1_000_000 if unit in {"tr", "triệu"} else 1))

    rows = session.execute(
        select(Category.name, Product.id, Product.name, Product.description, Product.price)
        .join(Category, Category.id == Product.category_id)
        .order_by(Product.price)
    ).all()
    keywords = [word for word in re.findall(r"[a-zA-ZÀ-ỹ0-9]+", normalized) if len(word) >= 2]
    results = []
    for category_name, product_id, name, description, price in rows:
        haystack = f"{category_name} {name} {description}".lower()
        if max_price is not None and price > max_price:
            continue
        score = sum(1 for word in keywords if word in haystack)
        if not keywords or score > 0:
            in_stock = session.scalar(
                select(func.count()).select_from(ProductStock).where(
                    ProductStock.product_id == product_id,
                    ProductStock.status == "available",
                )
            ) or 0
            results.append({"id": product_id, "name": name, "description": description, "price": price, "in_stock": bool(in_stock), "match_score": score})
    results.sort(key=lambda item: (-item["match_score"], item["price"]))
    return {"query": q, "max_price": max_price, "results": results[:20], "fallback": "keyword"}


@router.post("/ai/assistant")
async def ai_assistant(body: TriageIn) -> dict:
    return await triage_text(body.text, body.order_id)


@router.get("/admin/ai/status", dependencies=[Depends(require_admin)])
def ai_status(session: Session = Depends(get_session)) -> dict:
    configs = ensure_config(session)
    runs = session.scalars(select(AgentRun).order_by(AgentRun.started_at.desc()).limit(20)).all()
    return {
        "agents": [
            {
                "name": name,
                "enabled": bool(configs[name].enabled),
                "auto_apply": bool(configs[name].auto_apply),
                "paused_until": configs[name].paused_until.isoformat() if configs[name].paused_until else None,
                "last_run": next(({
                    "id": r.id,
                    "status": r.status,
                    "trigger": r.trigger_name,
                    "started_at": r.started_at.isoformat(),
                    "records_processed": r.records_processed,
                    "error": r.error_text,
                } for r in runs if r.agent_name == name), None),
            }
            for name in AGENT_NAMES
        ],
        "draft_actions": session.scalar(select(func.count()).select_from(AgentAction).where(AgentAction.status == "draft")) or 0,
        "open_risk_signals": session.scalar(select(func.count()).select_from(AgentRiskSignal).where(AgentRiskSignal.status == "open")) or 0,
    }


@router.post("/admin/ai/{agent_name}/run", dependencies=[Depends(require_admin)])
async def run_agent(agent_name: str, trigger_name: str = "manual", session: Session = Depends(get_session)) -> dict:
    if agent_name not in AGENT_NAMES:
        raise HTTPException(404, "Không có agent này")
    if not is_enabled(session, agent_name):
        raise HTTPException(409, "Agent đang tắt hoặc tạm dừng")
    run = start_run(session, agent_name, trigger_name)
    try:
        if agent_name == "product_updater":
            result = await run_product_updater(session, run.id)
        elif agent_name == "risk_scanner":
            result = run_risk_scanner(session, run.id)
        elif agent_name == "growth_merchandising":
            result = run_growth_merchandising(session, run.id)
        else:
            result = {"mode": "assist_only", "message": "Order Support tạo phản hồi theo API triage, không có tác vụ ghi dữ liệu"}
        finish_run(session, run, result, sum(int(v) for v in result.values() if isinstance(v, int)))
        return {"run_id": run.id, "status": run.status, "result": result}
    except Exception as exc:
        fail_run(session, run, exc)
        raise HTTPException(500, "Agent chạy thất bại; web vẫn hoạt động bình thường")


@router.get("/admin/ai/actions", dependencies=[Depends(require_admin)])
def list_actions(status: str | None = None, session: Session = Depends(get_session)) -> list[dict]:
    stmt = select(AgentAction).order_by(AgentAction.created_at.desc()).limit(200)
    if status:
        stmt = stmt.where(AgentAction.status == status)
    actions = session.scalars(stmt).all()
    return [{
        "id": a.id,
        "run_id": a.run_id,
        "agent_name": a.agent_name,
        "action_type": a.action_type,
        "subject_type": a.subject_type,
        "subject_id": a.subject_id,
        "payload": a.payload_json,
        "status": a.status,
        "idempotency_key": a.idempotency_key,
        "decided_by": a.decided_by,
        "decided_at": a.decided_at.isoformat() if a.decided_at else None,
        "created_at": a.created_at.isoformat(),
    } for a in actions]


@router.post("/admin/ai/actions/{action_id}/approve", dependencies=[Depends(require_admin)])
def approve_action(action_id: int, admin: User = Depends(require_admin), session: Session = Depends(get_session)) -> dict:
    action = session.get(AgentAction, action_id)
    if action is None:
        raise HTTPException(404, "Không có bản đề xuất")
    if action.status not in {"draft", "approved"}:
        raise HTTPException(409, "Bản đề xuất không ở trạng thái có thể duyệt")
    action.status = "approved"
    action.decided_by = admin.email
    action.decided_at = datetime.utcnow()
    action.result_json = {"approved": True, "sensitive_auto_mutation": False}
    session.commit()
    return {"id": action.id, "status": action.status}


@router.post("/admin/ai/actions/{action_id}/reject", dependencies=[Depends(require_admin)])
def reject_action(action_id: int, admin: User = Depends(require_admin), session: Session = Depends(get_session)) -> dict:
    action = session.get(AgentAction, action_id)
    if action is None:
        raise HTTPException(404, "Không có bản đề xuất")
    if action.status not in {"draft", "approved"}:
        raise HTTPException(409, "Bản đề xuất không ở trạng thái có thể hoàn tác")
    action.status = "rejected"
    action.decided_by = admin.email
    action.decided_at = datetime.utcnow()
    session.commit()
    return {"id": action.id, "status": action.status}


@router.post("/admin/ai/actions/{action_id}/rollback", dependencies=[Depends(require_admin)])
def rollback_action(action_id: int, admin: User = Depends(require_admin), session: Session = Depends(get_session)) -> dict:
    action = session.get(AgentAction, action_id)
    if action is None:
        raise HTTPException(404, "Không có bản đề xuất")
    action.status = "rolled_back"
    action.decided_by = admin.email
    action.decided_at = datetime.utcnow()
    session.commit()
    return {"id": action.id, "status": action.status}


@router.post("/admin/ai/{agent_name}/toggle", dependencies=[Depends(require_admin)])
def toggle_agent(agent_name: str, body: AgentToggle, session: Session = Depends(get_session)) -> dict:
    if agent_name not in AGENT_NAMES:
        raise HTTPException(404, "Không có agent này")
    config = session.get(AgentConfig, agent_name)
    if config is None:
        ensure_config(session)
        config = session.get(AgentConfig, agent_name)
    config.enabled = body.enabled
    config.auto_apply = body.auto_apply
    config.paused_until = datetime.utcnow() + timedelta(minutes=body.pause_minutes) if body.pause_minutes else None
    session.commit()
    return {"agent_name": agent_name, "enabled": config.enabled, "auto_apply": config.auto_apply, "paused_until": config.paused_until.isoformat() if config.paused_until else None}


@router.get("/admin/ai/risk", dependencies=[Depends(require_admin)])
def ai_risk(status: str = "open", limit: int = Query(default=100, ge=1, le=500), session: Session = Depends(get_session)) -> list[dict]:
    stmt = select(AgentRiskSignal).order_by(AgentRiskSignal.risk_score.desc(), AgentRiskSignal.created_at.desc()).limit(limit)
    if status:
        stmt = stmt.where(AgentRiskSignal.status == status)
    return [{
        "id": s.id,
        "run_id": s.run_id,
        "user_id": s.user_id,
        "risk_score": s.risk_score,
        "reasons": s.reasons_json,
        "status": s.status,
        "created_at": s.created_at.isoformat(),
    } for s in session.scalars(stmt).all()]
