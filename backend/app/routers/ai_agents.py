from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.agents.assistant_agent import recommend_products
from app.agents.product_agent import run_product_agent
from app.agents.user_scanner_agent import run_user_scanner_agent
from app.config import get_settings
from app.db import get_session
from app.models import AgentConfig, AgentLog, AIAlert, User
from app.security import require_admin

router = APIRouter(tags=["ai-automation"])
AGENT_NAMES = ("product_agent", "user_scanner_agent", "assistant_agent")


class RecommendIn(BaseModel):
    query: str = Field(min_length=2, max_length=300)


class AgentToggleIn(BaseModel):
    enabled: bool


@router.get("/admin/agents/status", dependencies=[Depends(require_admin)])
def agent_status(session: Session = Depends(get_session)) -> dict:
    settings = get_settings()
    agents = []
    for name in AGENT_NAMES:
        config = session.get(AgentConfig, name)
        last = session.scalar(
            select(AgentLog).where(AgentLog.agent_name == name).order_by(AgentLog.started_at.desc())
        )
        alerts = session.scalar(
            select(func.count()).select_from(AIAlert).where(AIAlert.agent_name == name, AIAlert.status == "open")
        ) or 0
        agents.append({
            "name": name,
            "enabled": bool(settings.ai_enabled and (config is None or config.enabled)),
            "last_run": None if last is None else {
                "started_at": last.started_at.isoformat(),
                "finished_at": last.finished_at.isoformat() if last.finished_at else None,
                "scanned_count": last.scanned_count,
                "summary": last.summary,
                "status": last.status,
                "error": last.error_text,
            },
            "open_alerts": alerts,
        })
    logs = session.scalars(select(AgentLog).order_by(AgentLog.started_at.desc()).limit(30)).all()
    alerts = session.scalars(
        select(AIAlert).where(AIAlert.status == "open").order_by(AIAlert.created_at.desc()).limit(100)
    ).all()
    return {
        "ai_enabled": settings.ai_enabled,
        "scan_interval_seconds": settings.ai_scan_interval_seconds,
        "llm_configured": bool(settings.llm_api_key),
        "agents": agents,
        "logs": [{
            "id": log.id,
            "agent_name": log.agent_name,
            "started_at": log.started_at.isoformat(),
            "finished_at": log.finished_at.isoformat() if log.finished_at else None,
            "scanned_count": log.scanned_count,
            "summary": log.summary,
            "details": log.details_json,
            "status": log.status,
            "error": log.error_text,
        } for log in logs],
        "alerts": [{
            "id": alert.id,
            "agent_name": alert.agent_name,
            "alert_type": alert.alert_type,
            "severity": alert.severity,
            "subject_type": alert.subject_type,
            "subject_id": alert.subject_id,
            "title": alert.title,
            "message": alert.message,
            "payload": alert.payload_json,
            "status": alert.status,
            "created_at": alert.created_at.isoformat(),
        } for alert in alerts],
    }


@router.post("/admin/agents/{agent_name}/run", dependencies=[Depends(require_admin)])
def run_agent_now(agent_name: str, session: Session = Depends(get_session)) -> dict:
    if agent_name not in AGENT_NAMES:
        raise HTTPException(404, "Không có agent này")
    if not get_settings().ai_enabled:
        raise HTTPException(409, "AI automation đang tắt trong backend/.env")
    if agent_name == "assistant_agent":
        log = AgentLog(
            agent_name="assistant_agent",
            started_at=datetime.utcnow(),
            finished_at=datetime.utcnow(),
            scanned_count=0,
            summary="Assistant Agent chạy theo yêu cầu khách; không thực hiện mutation.",
            details_json={"mode": "on_demand"},
            status="success",
        )
        session.add(log)
        session.commit()
        return {"agent_name": agent_name, "status": "success", "result": {"mode": "on_demand"}}
    try:
        if agent_name == "product_agent":
            result = run_product_agent(session)
        else:
            result = run_user_scanner_agent(session)
        return {"agent_name": agent_name, "status": "success", "result": result}
    except Exception as exc:
        log = AgentLog(
            agent_name=agent_name,
            started_at=datetime.utcnow(),
            finished_at=datetime.utcnow(),
            scanned_count=0,
            summary="Agent chạy thất bại.",
            details_json=None,
            status="failed",
            error_text=f"{type(exc).__name__}: {str(exc)[:900]}",
        )
        session.add(log)
        session.commit()
        raise HTTPException(500, "Agent chạy thất bại; web vẫn hoạt động bình thường")


@router.post("/admin/agents/{agent_name}/toggle", dependencies=[Depends(require_admin)])
def toggle_agent(agent_name: str, body: AgentToggleIn, session: Session = Depends(get_session)) -> dict:
    if agent_name not in AGENT_NAMES:
        raise HTTPException(404, "Không có agent này")
    config = session.get(AgentConfig, agent_name)
    if config is None:
        config = AgentConfig(agent_name=agent_name, enabled=body.enabled, auto_apply=False)
        session.add(config)
    else:
        config.enabled = body.enabled
    session.commit()
    return {"agent_name": agent_name, "enabled": body.enabled}


@router.post("/ai/recommend")
async def ai_recommend(body: RecommendIn, session: Session = Depends(get_session)) -> dict:
    result = await recommend_products(session, body.query)
    log = AgentLog(
        agent_name="assistant_agent",
        started_at=datetime.utcnow(),
        finished_at=datetime.utcnow(),
        scanned_count=len(result["results"]),
        summary=f"Đề xuất {len(result['results'])} sản phẩm cho yêu cầu người dùng.",
        details_json={"query": body.query, "mode": result["mode"], "results": result["results"][:20]},
        status="success",
    )
    session.add(log)
    session.commit()
    return result
