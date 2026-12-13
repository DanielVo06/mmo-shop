from datetime import datetime

from app.agents.provider import complete

FAQ = (
    ("nạp", "Nạp tiền bằng VietQR: chọn Nạp tiền, chuyển khoản đúng nội dung NAP<id tài khoản>. Không tự nêu số dư nếu chưa có giao dịch."),
    ("chưa cộng", "Kiểm tra mã giao dịch, số tiền và nội dung NAP<id>. Nếu chuyển đủ nhưng chưa cộng, cung cấp mã giao dịch cho Admin."),
    ("tài khoản", "Kiểm tra tài khoản trong mục Đơn hàng, copy/tải .txt và thử đăng nhập theo hướng dẫn của từng sản phẩm."),
    ("mua", "Chọn sản phẩm, xem tồn kho và số dư, sau đó xác nhận số lượng trong cửa sổ mua."),
)


async def triage_text(text: str, order_id: int | None = None) -> dict:
    normalized = (text or "").lower()
    category = "other"
    response = "Mình cần mã đơn hàng và mô tả ngắn sự cố để Admin hỗ trợ chính xác hơn."
    for keyword, faq in FAQ:
        if keyword in normalized:
            category = "topup" if keyword in {"nạp", "chưa cộng"} else "account" if keyword == "tài khoản" else "purchase"
            response = faq
            break
    ai_text = await complete(
        f"Câu hỏi khách: {text}\nMã đơn: {order_id or 'không có'}\nHãy soạn câu trả lời ngắn, không yêu cầu mật khẩu.",
        "Bạn là trợ lý hỗ trợ MMO. Không nói rằng đã hoàn tiền hoặc thay đổi dữ liệu khi chưa admin xác nhận.",
    )
    if ai_text:
        response = ai_text
    return {
        "category": category,
        "suggested_response": response,
        "requires_admin": category == "other" or "khiếu" in normalized or "hoàn" in normalized,
        "generated_at": datetime.utcnow().isoformat(timespec="seconds") + "Z",
    }
