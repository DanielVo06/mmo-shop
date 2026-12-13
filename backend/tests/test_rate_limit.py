from tests.conftest import make_headers

LOGIN = {"email": "a@b.com", "password": "sai-mat-khau"}


def test_login_rate_limited(client):
    codes = [client.post("/auth/login", json=LOGIN).status_code for _ in range(11)]
    assert codes[:10] == [401] * 10 and codes[10] == 429


def test_login_limit_resets_between_windows(client):
    from app.limiter import limiter
    for _ in range(11):
        client.post("/auth/login", json=LOGIN)
    limiter.reset()
    assert client.post("/auth/login", json=LOGIN).status_code == 401


def test_buy_rate_limited_per_user(client, session):
    h1 = make_headers(client, session, "u1@shop.com")
    h2 = make_headers(client, session, "u2@shop.com")
    body = {"product_id": 1, "quantity": 1}  # sản phẩm không tồn tại: 404, vẫn tính vào giới hạn
    codes = [client.post("/buy", json=body, headers=h1).status_code for _ in range(31)]
    assert codes[:30] == [404] * 30 and codes[30] == 429
    assert client.post("/buy", json=body, headers=h2).status_code == 404  # user khác không bị ảnh hưởng


def test_other_routes_not_limited(client):
    assert all(client.get("/health").status_code == 200 for _ in range(40))
