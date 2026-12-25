from datetime import date, timedelta

TODAY = str(date.today())


def test_health_crud(client, user):
    r = client.post("/api/health", headers=user, json={"day": TODAY, "weight": 70, "height": 175})
    assert r.status_code == 201
    url = f"/api/health/{r.json()['id']}"
    assert client.post("/api/health", headers=user, json={"day": TODAY, "weight": 71}).status_code == 409
    updated = client.patch(url, headers=user, json={"sys": 120, "dia": 80}).json()
    assert updated["weight"] == 70 and updated["sys"] == 120
    assert len(client.get("/api/health", headers=user).json()) == 1
    assert client.delete(url, headers=user).status_code == 204
    assert client.get(url, headers=user).status_code == 404


def test_negative_weight_returns_422(client, user):
    r = client.post("/api/health", headers=user, json={"day": TODAY, "weight": -10, "height": 175})
    assert r.status_code == 422
    error = r.json()["detail"][0]
    assert error["loc"] == ["body", "weight"] and error["type"] == "greater_than_equal"
    assert error["msg"].startswith("Значение должно быть не меньше 20")


def test_health_rules(client, user):
    tomorrow = str(date.today() + timedelta(days=1))
    for body in ({"day": tomorrow, "weight": 70}, {"day": TODAY}, {"day": TODAY, "sys": 120},
                 {"day": TODAY, "sys": 80, "dia": 120}, {"day": "не дата", "weight": 70}):
        assert client.post("/api/health", headers=user, json=body).status_code == 422, body


def test_patch_checks_whole_record(client, user):
    r = client.post("/api/health", headers=user, json={"day": TODAY, "sys": 120, "dia": 80})
    url = f"/api/health/{r.json()['id']}"
    assert client.patch(url, headers=user, json={"sys": 70}).status_code == 422
    assert client.get(url, headers=user).json()["sys"] == 120


def test_foreign_records_are_hidden(client, user, other):
    entry = client.post("/api/health", headers=user, json={"day": TODAY, "weight": 70}).json()
    food = client.post("/api/food", headers=user, json={"day": TODAY, "name": "Каша", "meal": "Завтрак", "calories": 350}).json()
    url = f"/api/health/{entry['id']}"
    assert client.get(url, headers=other).status_code == 404
    assert client.patch(url, headers=other, json={"weight": 90}).status_code == 404
    assert client.delete(url, headers=other).status_code == 404
    assert client.delete(f"/api/food/{food['id']}", headers=other).status_code == 404
    assert client.get("/api/health", headers=other).json() == []


def test_food_water_habits_and_reset(client, user):
    client.post("/api/food", headers=user, json={"day": TODAY, "name": "Каша", "meal": "Завтрак", "calories": 350})
    assert client.get("/api/food", headers=user, params={"date": TODAY}).json()[0]["calories"] == 350
    assert client.put(f"/api/water/{TODAY}", headers=user, json={"amount_ml": 250}).json()["amount_ml"] == 250
    assert client.put(f"/api/water/{TODAY}", headers=user, json={"amount_ml": -1}).status_code == 422
    for _ in range(2):  # повторная отметка не создаёт дубликат
        r = client.put(f"/api/habits/{TODAY}/0", headers=user, json={"done": True})
    assert r.json()["completed"] == [0]
    assert client.put(f"/api/habits/{TODAY}/9", headers=user, json={"done": True}).status_code == 422
    assert client.delete("/api/diary", headers=user).status_code == 204
    assert client.get("/api/food", headers=user, params={"date": TODAY}).json() == []
    assert client.get(f"/api/water/{TODAY}", headers=user).json()["amount_ml"] == 0
