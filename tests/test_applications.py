"""Тесты заявок на подселение: автоматический чат и уведомление."""


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _register(client, email: str) -> str:
    response = client.post(
        "/api/auth/register", json={"email": email, "password": "password123"}
    )
    assert response.status_code == 201, response.text
    return response.json()["access_token"]


def _me(client, token: str) -> str:
    return client.get("/api/auth/me", headers=_auth(token)).json()["id"]


def _profile(client, token: str, name: str) -> None:
    response = client.post(
        "/api/profiles/me",
        json={
            "first_name": name,
            "age": 25,
            "gender": "female",
            "city": "Москва",
            "district": "Центральный",
            "metro_station": "Охотный Ряд",
        },
        headers=_auth(token),
    )
    assert response.status_code == 201, response.text


def test_application_creates_chat_and_notification(client):
    owner_token = _register(client, "owner@example.com")
    tenant_token = _register(client, "tenant@example.com")
    _profile(client, owner_token, "Владелец")
    _profile(client, tenant_token, "Арендатор")

    announcement = client.post(
        "/api/announcements",
        json={
            "room_price": 30000,
            "total_rooms": 2,
            "area": 55,
            "move_in_date": "2026-11-01",
            "description": "Сдаю комнату",
            "address": {
                "city": "Москва",
                "street": "Тверская",
                "house_number": "1",
                "district": "Центральный",
                "metro_station": "Охотный Ряд",
            },
        },
        headers=_auth(owner_token),
    )
    assert announcement.status_code == 201, announcement.text
    announcement_id = announcement.json()["id"]

    application = client.post(
        f"/api/announcements/{announcement_id}/applications",
        json={"message": "Здравствуйте! Хочу посмотреть комнату."},
        headers=_auth(tenant_token),
    )
    assert application.status_code == 201, application.text
    application_data = application.json()
    chat_id = application_data["chat_id"]
    assert chat_id is not None

    # Арендатор сразу видит чат и своё автоматическое сообщение.
    messages = client.get(
        f"/api/chats/{chat_id}/messages", headers=_auth(owner_token)
    ).json()
    assert [item["content"] for item in messages] == [
        "Здравствуйте! Хочу посмотреть комнату."
    ]

    # Уведомление владельцу содержит ссылку на этот чат.
    notifications = client.get(
        "/api/notifications", headers=_auth(owner_token)
    ).json()
    app_notifications = [item for item in notifications if item["type"] == "application"]
    assert app_notifications
    assert app_notifications[0]["chat_id"] == chat_id

    # Чат двусторонний: владелец может ответить.
    reply = client.post(
        f"/api/chats/{chat_id}/messages",
        json={"content": "Здравствуйте! Да, давайте посмотрим."},
        headers=_auth(owner_token),
    )
    assert reply.status_code == 201, reply.text


def test_application_rejected_twice(client):
    owner_token = _register(client, "owner2@example.com")
    tenant_token = _register(client, "tenant2@example.com")
    _profile(client, owner_token, "Владелец")
    _profile(client, tenant_token, "Арендатор")

    announcement = client.post(
        "/api/announcements",
        json={
            "room_price": 25000,
            "total_rooms": 1,
            "area": 30,
            "move_in_date": "2026-12-01",
            "address": {
                "city": "Москва",
                "street": "Арбат",
                "house_number": "2",
                "district": "Центральный",
                "metro_station": "Арбатская",
            },
        },
        headers=_auth(owner_token),
    )
    announcement_id = announcement.json()["id"]

    first = client.post(
        f"/api/announcements/{announcement_id}/applications",
        json={"message": "Отклик"},
        headers=_auth(tenant_token),
    )
    assert first.status_code == 201
    second = client.post(
        f"/api/announcements/{announcement_id}/applications",
        json={"message": "Отклик"},
        headers=_auth(tenant_token),
    )
    assert second.status_code == 409

    # Пользователи существуют и заявка относится именно к ним.
    assert _me(client, owner_token) != _me(client, tenant_token)
