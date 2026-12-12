from sqlalchemy import inspect

EXPECTED_TABLES = {"users", "categories", "products", "product_stocks", "orders", "transactions"}


def test_six_tables_exist(engine):
    assert set(inspect(engine).get_table_names()) == EXPECTED_TABLES


def test_stock_indexes(engine):
    indexed_cols = {tuple(ix["column_names"]) for ix in inspect(engine).get_indexes("product_stocks")}
    flat = {c for cols in indexed_cols for c in cols}
    assert "status" in flat
    assert "product_id" in flat


def test_stock_has_foreign_keys(engine):
    fks = inspect(engine).get_foreign_keys("product_stocks")
    assert any(fk["referred_table"] == "products" for fk in fks)


def test_models_match_schema(session):
    from app.models import User, Category, Product, ProductStock, Order, Transaction
    u = User(email="a@b.c", password_hash="x", api_key="k" * 32)
    session.add(u); session.flush()
    c = Category(name="Gmail"); session.add(c); session.flush()
    p = Product(category_id=c.id, name="Gmail cổ", description="d", price=5000)
    session.add(p); session.flush()
    s = ProductStock(product_id=p.id, account_data="u|p|2fa", data_hash="h" * 64)
    session.add(s); session.flush()
    o = Order(user_id=u.id, product_id=p.id, quantity=1, total=5000)
    session.add(o); session.flush()
    t = Transaction(user_id=u.id, type="purchase", amount=-5000, balance_after=0)
    session.add(t); session.commit()
    assert u.balance == 0 and u.role == "user" and s.status == "available"
