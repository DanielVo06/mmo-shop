from app.models import User
from app.services.purchase import purchase
from tests.test_purchase import seed


def bought(session):
    uid, pid = seed(session, balance=20000, price=5000, stock=("a|1", "b|2", "c|3", "d|4"))
    purchase(session, uid, pid, 3)  # a, b, c đã bán; d còn trong kho
    return uid


def post(client, headers, text):
    return client.post("/admin/stock/dead-bulk", json={"text": text}, headers=headers)


def test_bulk_requires_admin(client, user_headers):
    assert client.post("/admin/stock/dead-bulk", json={"text": "a"}).status_code == 401
    assert post(client, user_headers, "a").status_code == 403
    assert client.get("/admin/categories", headers=user_headers).status_code == 403


def test_bulk_refunds_each_line_once_and_reports(client, session, admin_headers):
    uid = bought(session)
    r = post(client, admin_headers, "a|1\nb|2\n  a|1 \nzzz|0\nd|4\n").json()["results"]
    assert r == [
        {"line": "a|1", "status": "refunded", "refunded": 5000},
        {"line": "b|2", "status": "refunded", "refunded": 5000},
        {"line": "zzz|0", "status": "not_found", "refunded": 0},
        {"line": "d|4", "status": "not_sold", "refunded": 0},
    ]
    session.commit(); session.expire_all()  # kết thúc giao dịch cũ để thấy dữ liệu mới
    assert session.get(User, uid).balance == 5000 + 10000
    again = post(client, admin_headers, "a|1\nc|3").json()["results"]
    assert [x["status"] for x in again] == ["already_refunded", "refunded"]
    session.commit(); session.expire_all()  # kết thúc giao dịch cũ để thấy dữ liệu mới
    assert session.get(User, uid).balance == 5000 + 15000


def test_bulk_rejects_too_many_lines(client, admin_headers):
    assert post(client, admin_headers, "\n".join(f"x|{i}" for i in range(501))).status_code == 422


def test_list_categories_includes_empty_ones(client, admin_headers):
    client.post("/admin/categories", json={"name": "Trống"}, headers=admin_headers)
    assert [c["name"] for c in client.get("/admin/categories", headers=admin_headers).json()] == ["Trống"]
