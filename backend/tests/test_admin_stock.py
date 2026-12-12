from app.models import ProductStock


def make_product(client, admin_headers, price=5000, cat="Gmail", name="Gmail cổ"):
    c = client.post("/admin/categories", json={"name": cat}, headers=admin_headers).json()
    p = client.post("/admin/products", headers=admin_headers,
                    json={"category_id": c["id"], "name": name, "description": "mô tả", "price": price})
    assert p.status_code == 201
    return c["id"], p.json()["id"]


def import_text(client, admin_headers, pid, text):
    return client.post(f"/admin/products/{pid}/stock", json={"text": text}, headers=admin_headers)


def test_admin_endpoints_require_admin(client, admin_headers, user_headers):
    _, pid = make_product(client, admin_headers)
    assert client.post("/admin/categories", json={"name": "x"}).status_code == 401
    assert client.post("/admin/categories", json={"name": "x"}, headers=user_headers).status_code == 403
    assert client.post(f"/admin/products/{pid}/stock", json={"text": "a"}, headers=user_headers).status_code == 403


def test_product_price_must_be_positive_and_category_exists(client, admin_headers):
    c = client.post("/admin/categories", json={"name": "Gmail"}, headers=admin_headers).json()
    bad_price = client.post("/admin/products", headers=admin_headers,
                            json={"category_id": c["id"], "name": "x", "description": "", "price": 0})
    assert bad_price.status_code == 422
    no_cat = client.post("/admin/products", headers=admin_headers,
                         json={"category_id": 999, "name": "x", "description": "", "price": 1000})
    assert no_cat.status_code == 404


def test_import_creates_available_rows(client, session, admin_headers):
    _, pid = make_product(client, admin_headers)
    r = import_text(client, admin_headers, pid, "u1|p1|2fa1\nu2|p2|2fa2")
    assert r.status_code == 200 and r.json() == {"added": 2, "skipped_duplicate": 0}
    rows = session.query(ProductStock).filter_by(product_id=pid).all()
    assert len(rows) == 2 and {x.status for x in rows} == {"available"}
    assert {x.account_data for x in rows} == {"u1|p1|2fa1", "u2|p2|2fa2"}


def test_import_skips_rows_already_in_stock(client, session, admin_headers):
    _, pid = make_product(client, admin_headers)
    import_text(client, admin_headers, pid, "u1|p1\nu2|p2")
    r = import_text(client, admin_headers, pid, "u1|p1\nu2|p2")
    assert r.json() == {"added": 0, "skipped_duplicate": 2}
    assert session.query(ProductStock).filter_by(product_id=pid).count() == 2


def test_import_messy_paste_counts(client, session, admin_headers):
    _, pid = make_product(client, admin_headers)
    import_text(client, admin_headers, pid, "old|1")
    # 5 dòng có dữ liệu: 1 trùng kho cũ, 1 trùng trong lần dán, 3 mới hợp lệ (có dòng trống và khoảng trắng thừa)
    text = "  new|1  \n\nnew|2\nnew|1\nold|1\n \nnew|3\n"
    r = import_text(client, admin_headers, pid, text)
    assert r.json() == {"added": 3, "skipped_duplicate": 2}
    assert session.query(ProductStock).filter_by(product_id=pid).count() == 4


def test_same_line_allowed_in_different_products(client, session, admin_headers):
    _, p1 = make_product(client, admin_headers, name="A")
    _, p2 = make_product(client, admin_headers, name="B", cat="Facebook")
    assert import_text(client, admin_headers, p1, "u|p").json()["added"] == 1
    assert import_text(client, admin_headers, p2, "u|p").json()["added"] == 1


def test_import_unknown_product_404(client, admin_headers):
    assert import_text(client, admin_headers, 999, "a|b").status_code == 404


def test_products_list_is_public_and_counts_stock_and_sold(client, session, admin_headers):
    _, pid = make_product(client, admin_headers, price=7000)
    _, empty_pid = make_product(client, admin_headers, name="Rỗng", cat="Facebook")
    import_text(client, admin_headers, pid, "a|1\nb|2\nc|3")
    session.query(ProductStock).filter_by(account_data="a|1").update({"status": "sold"})
    session.commit()
    r = client.get("/products")  # không cần đăng nhập
    assert r.status_code == 200
    assert "account_data" not in r.text and "a|1" not in r.text
    by_cat = {c["name"]: c["products"] for c in r.json()}
    gmail = by_cat["Gmail"][0]
    assert (gmail["id"], gmail["price"], gmail["in_stock"], gmail["sold"]) == (pid, 7000, 2, 1)
    empty = by_cat["Facebook"][0]
    assert (empty["id"], empty["in_stock"], empty["sold"]) == (empty_pid, 0, 0)
