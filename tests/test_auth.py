def test_register_and_profile(client, user):
    profile = client.get("/api/profile", headers=user).json()
    assert profile["name"] == "Тест" and profile["role"] == "customer"
    assert "password" not in str(profile)


def test_duplicate_email_and_wrong_password(client, user):
    again = {"name": "X", "email": "USER@example.com", "password": "password1"}
    assert client.post("/api/auth/register", json=again).status_code == 409
    bad = client.post("/api/auth/token", data={"username": "user@example.com", "password": "wrong"})
    assert bad.status_code == 401


def test_cannot_register_as_admin(client):
    data = {"name": "X", "email": "x@example.com", "password": "password1", "role": "admin"}
    assert client.post("/api/auth/register", json=data).json()["role"] == "customer"


def test_token_required(client):
    for path in ("/api/profile", "/api/health", "/api/cart", "/api/orders"):
        assert client.get(path).status_code == 401
    assert client.get("/api/health", headers={"Authorization": "Bearer broken"}).status_code == 401


def test_profile_update_and_validation(client, user):
    r = client.patch("/api/profile", headers=user, json={"water_goal": 2500, "theme": "dark"})
    assert r.json()["water_goal"] == 2500 and r.json()["theme"] == "dark"
    assert client.patch("/api/profile", headers=user, json={"water_goal": 10}).status_code == 422
