import hashlib
from dataclasses import dataclass

from sqlalchemy.dialects.mysql import insert as mysql_insert
from sqlalchemy.orm import Session

from app.models import ProductStock
from app.stock_parser import parse_stock_lines


@dataclass
class ImportResult:
    added: int
    skipped_duplicate: int


def import_stock(session: Session, product_id: int, text: str) -> ImportResult:
    non_blank = sum(1 for line in text.splitlines() if line.strip())
    lines = parse_stock_lines(text)
    if not lines:
        return ImportResult(added=0, skipped_duplicate=0)
    rows = [
        {
            "product_id": product_id,
            "account_data": line,
            "data_hash": hashlib.sha256(line.encode()).hexdigest(),
            "status": "available",
        }
        for line in lines
    ]
    # INSERT IGNORE + UNIQUE(product_id, data_hash): dòng đã có trong kho bị bỏ qua, không lỗi
    result = session.connection().execute(mysql_insert(ProductStock).prefix_with("IGNORE"), rows)
    session.commit()
    added = result.rowcount
    return ImportResult(added=added, skipped_duplicate=non_blank - added)
