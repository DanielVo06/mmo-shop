import jwt
from fastapi import Request
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.config import get_settings

LOGIN_LIMIT = "10/minute"
BUY_LIMIT = "30/minute"


def user_or_ip(request: Request) -> str:
    """Khóa đếm theo user (đọc từ JWT, không cần database); token thiếu hoặc sai thì đếm theo IP."""
    auth = request.headers.get("authorization", "")
    if auth.lower().startswith("bearer "):
        try:
            sub = jwt.decode(auth[7:], get_settings().jwt_secret, algorithms=["HS256"])["sub"]
            return f"user:{sub}"
        except (jwt.PyJWTError, KeyError):
            pass
    return get_remote_address(request)


limiter = Limiter(key_func=get_remote_address)
