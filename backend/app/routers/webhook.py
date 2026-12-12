import hmac

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import get_session
from app.services.topup import apply_topup

router = APIRouter(tags=["webhook"])


def verify_webhook_secret(authorization: str = Header(default="")) -> None:
    """SePay gửi header `Authorization: Apikey <khóa>`."""
    expected = f"Apikey {get_settings().webhook_secret}"
    if not hmac.compare_digest(authorization.encode(), expected.encode()):
        raise HTTPException(401, "Sai khóa webhook")


class BankWebhook(BaseModel):
    id: int | str
    transferType: str
    transferAmount: int
    content: str = ""


@router.post("/webhook/bank", dependencies=[Depends(verify_webhook_secret)])
def bank_webhook(body: BankWebhook, session: Session = Depends(get_session)) -> dict:
    if body.transferType != "in":
        return {"success": True, "result": "ignored"}
    result = apply_topup(session, f"sepay:{body.id}", body.transferAmount, body.content)
    return {"success": True, "result": result}
