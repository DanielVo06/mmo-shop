from datetime import datetime

from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import AgentConfig, AgentRun

AGENT_NAMES = (
    "product_updater",
    "risk_scanner",
    "order_support",
    "growth_merchandising",
)


def ensure_config(session: Session) -> dict[str, AgentConfig]:
    configs = {c.agent_name: c for c in session.query(AgentConfig).all()}
    defaults = {
        "product_updater": get_settings().ai_product_auto_apply,
        "risk_scanner": get_settings().ai_risk_auto_apply,
        "order_support": False,
        "growth_merchandising": get_settings().ai_growth_auto_apply,
    }
    for name in AGENT_NAMES:
        if name not in configs:
            config = AgentConfig(agent_name=name, enabled=get_settings().ai_enabled, auto_apply=defaults[name])
            session.add(config)
    session.commit()
    return {c.agent_name: c for c in session.query(AgentConfig).all()}


def is_enabled(session: Session, agent_name: str) -> bool:
    if not get_settings().ai_enabled:
        return False
    config = ensure_config(session).get(agent_name)
    if config is None or not config.enabled:
        return False
    if config.paused_until and config.paused_until > datetime.utcnow():
        return False
    return True


def start_run(session: Session, agent_name: str, trigger_name: str = "manual") -> AgentRun:
    run = AgentRun(agent_name=agent_name, status="running", trigger_name=trigger_name)
    session.add(run)
    session.commit()
    session.refresh(run)
    return run


def finish_run(session: Session, run: AgentRun, result: dict, records_processed: int) -> AgentRun:
    run.status = "success"
    run.finished_at = datetime.utcnow()
    run.records_processed = records_processed
    run.result_json = result
    session.commit()
    return run


def fail_run(session: Session, run: AgentRun, exc: Exception) -> AgentRun:
    run.status = "failed"
    run.finished_at = datetime.utcnow()
    run.error_text = f"{type(exc).__name__}: {str(exc)[:900]}"
    session.commit()
    return run


def action_key(agent_name: str, action_type: str, subject_type: str, subject_id: int | None) -> str:
    subject = subject_id if subject_id is not None else "none"
    return f"{agent_name}:{action_type}:{subject_type}:{subject}"
