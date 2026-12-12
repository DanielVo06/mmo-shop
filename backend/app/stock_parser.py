def parse_stock_lines(text: str) -> list[str]:
    """Tách văn bản dán vào thành các dòng hàng: bỏ khoảng trắng thừa, dòng trống, dòng trùng (giữ thứ tự)."""
    seen: dict[str, None] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if line:
            seen.setdefault(line)
    return list(seen)
