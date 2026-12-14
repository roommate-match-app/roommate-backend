"""Проверка локализации ошибок API."""


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_validation_errors_are_russian(client):
    invalid_email = client.post(
        "/api/auth/register",
        json={"email": "not-an-email", "password": "password123"},
    )
    assert invalid_email.status_code == 422
    assert "электронн" in invalid_email.json()["detail"].lower()

    short_password = client.post(
        "/api/auth/register",
        json={"email": "user@example.com", "password": "123"},
    )
    assert short_password.status_code == 422
    assert "пароль" in short_password.json()["detail"].lower()


def test_missing_profile_fields_are_russian(client):
    token = client.post(
        "/api/auth/register",
        json={"email": "user@example.com", "password": "password123"},
    ).json()["access_token"]
    response = client.post(
        "/api/profiles/me",
        json={"first_name": "Иван"},
        headers=_auth(token),
    )
    assert response.status_code == 422
    detail = response.json()["detail"].lower()
    assert "обязательно" in detail
    assert "возраст" in detail


def test_invalid_uuid_is_russian(client):
    token = client.post(
        "/api/auth/register",
        json={"email": "user@example.com", "password": "password123"},
    ).json()["access_token"]
    response = client.get("/api/profiles/not-a-uuid", headers=_auth(token))
    assert response.status_code == 422
    assert "идентификатор" in response.json()["detail"].lower()


def test_default_404_is_russian(client):
    response = client.get("/api/does-not-exist")
    assert response.status_code == 404
    assert response.json()["detail"] == "Запись не найдена"


def test_missing_token_is_russian(client):
    response = client.get("/api/profiles/me")
    assert response.status_code == 401
    assert "учётные данные" in response.json()["detail"].lower()
