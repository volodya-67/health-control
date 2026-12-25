ORDER = {"address": "г. Кокшетау, ул. Абая, 76", "phone": "+7 700 000 00 00"}


def product(client, name="Пульсоксиметр"):
    return client.get("/api/products", params={"q": name}).json()["items"][0]


def test_catalog_search_filters_pagination(client):
    first = client.get("/api/products").json()
    second = client.get("/api/products", params={"page": 2}).json()
    assert first["total"] == 14 and first["pages"] == 3 and len(first["items"]) == 6
    assert not {p["id"] for p in first["items"]} & {p["id"] for p in second["items"]}
    assert client.get("/api/products", params={"q": "ТОНОМЕТР"}).json()["total"] == 2
    assert client.get("/api/products", params={"q": "%"}).json()["total"] == 0
    prices = [p["price"] for p in client.get("/api/products", params={
        "min_price": 5000, "max_price": 13000, "sort": "price_asc", "page_size": 50}).json()["items"]]
    assert prices == sorted(prices) and all(5000 <= p <= 13000 for p in prices)
    category = client.get("/api/categories").json()[0]
    items = client.get("/api/products", params={"category_id": category["id"]}).json()["items"]
    assert items and all(p["category"]["id"] == category["id"] for p in items)
    assert client.get("/api/products", params={"min_price": 9, "max_price": 1}).status_code == 422
    assert client.get("/api/products/9999").status_code == 404


def test_cart_and_order(client, user, admin):
    p = product(client)
    cart = client.post("/api/cart/items", headers=user, json={"product_id": p["id"], "quantity": 1}).json()
    url = f"/api/cart/items/{cart['items'][0]['id']}"
    assert client.patch(url, headers=user, json={"quantity": 2}).json()["total"] == p["price"] * 2
    assert client.patch(url, headers=user, json={"quantity": 0}).status_code == 422
    order = client.post("/api/orders", headers=user, json=ORDER)
    assert order.status_code == 201 and order.json()["total"] == p["price"] * 2
    assert client.get("/api/cart", headers=user).json()["items"] == []
    assert product(client)["stock"] == p["stock"] - 2
    # Изменение цены и удаление товара не меняют историю заказов.
    client.patch(f"/api/admin/products/{p['id']}", headers=admin, json={"price": 1})
    client.delete(f"/api/admin/products/{p['id']}", headers=admin)
    assert client.get("/api/orders", headers=user).json()[0]["items"][0]["unit_price"] == p["price"]


def test_not_enough_stock_keeps_cart_and_stock(client, user, admin):
    a, b = product(client), product(client, "Фитнес-браслет")
    for p in (a, b):
        client.post("/api/cart/items", headers=user, json={"product_id": p["id"], "quantity": 2})
    assert client.post("/api/cart/items", headers=user, json={"product_id": a["id"], "quantity": 90}).status_code == 409
    client.patch(f"/api/admin/products/{b['id']}", headers=admin, json={"stock": 1})
    assert client.post("/api/orders", headers=user, json=ORDER).status_code == 409
    assert product(client)["stock"] == a["stock"]
    assert len(client.get("/api/cart", headers=user).json()["items"]) == 2
    assert client.get("/api/orders", headers=user).json() == []


def test_empty_cart_and_foreign_cart(client, user, other):
    assert client.post("/api/orders", headers=user, json=ORDER).status_code == 409
    cart = client.post("/api/cart/items", headers=user, json={"product_id": product(client)["id"]}).json()
    assert client.delete(f"/api/cart/items/{cart['items'][0]['id']}", headers=other).status_code == 404


def test_admin_only(client, user, admin):
    category = client.get("/api/categories").json()[0]["id"]
    data = {"category_id": category, "name": "Новый товар", "price": 1000, "stock": 3}
    assert client.post("/api/admin/products", json=data).status_code == 401
    assert client.post("/api/admin/products", headers=user, json=data).status_code == 403
    assert client.get("/api/admin/orders", headers=user).status_code == 403
    created = client.post("/api/admin/products", headers=admin, json=data)
    assert created.status_code == 201
    url = f"/api/admin/products/{created.json()['id']}"
    assert client.patch(url, headers=admin, json={"price": 900}).json()["price"] == 900
    assert client.patch(url, headers=admin, json={"price": -5}).status_code == 422
    assert client.delete(url, headers=admin).status_code == 204
    assert client.get(f"/api/products/{created.json()['id']}").status_code == 404


def test_categories_and_order_status(client, user, admin):
    new = client.post("/api/admin/categories", headers=admin, json={"name": "Новая"})
    assert new.status_code == 201
    assert client.post("/api/admin/categories", headers=admin, json={"name": "Новая"}).status_code == 409
    url = f"/api/admin/categories/{new.json()['id']}"
    assert client.patch(url, headers=admin, json={"name": "Другая"}).json()["name"] == "Другая"
    assert client.delete(url, headers=admin).status_code == 204
    used = product(client)["category"]["id"]
    assert client.delete(f"/api/admin/categories/{used}", headers=admin).status_code == 409
    client.post("/api/cart/items", headers=user, json={"product_id": product(client)["id"]})
    order = client.post("/api/orders", headers=user, json=ORDER).json()
    r = client.patch(f"/api/admin/orders/{order['id']}", headers=admin, json={"status": "доставлен"})
    assert r.json()["status"] == "доставлен"


def test_pages_and_docs(client):
    for path in ("/", "/catalog", "/catalog?q=весы&min_price=&page=abc", "/product/1", "/login", "/cart",
                 "/orders", "/admin", "/docs", "/redoc", "/static/app.js", "/static/style.css"):
        assert client.get(path).status_code == 200, path
    assert client.get("/catalog", params={"q": "<script>alert(1)</script>"}).text.count("<script>alert(1)") == 0
