"""Тесты новых возможностей объявлений: фото, тип объекта, скрытие, удаление."""

import uuid

from app.core.config import settings
from app.db.models import AnnouncementPhoto


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _register(client, email: str) -> str:
    response = client.post(
        "/api/auth/register", json={"email": email, "password": "password123"}
    )
    assert response.status_code == 201, response.text
    return response.json()["access_token"]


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


def _payload(**overrides):
    data = {
        "title": "Светлая студия у метро",
        "rental_type": "apartment",
        "room_price": 45000,
        "total_rooms": 0,
        "area": 32,
        "move_in_date": "2026-12-20",
        "description": "Уютная студия",
        "address": {
            "city": "Москва",
            "street": "Тверская",
            "house_number": "1",
            "district": "",
            "metro_station": "Охотный Ряд",
        },
        "photos": [],
    }
    data.update(overrides)
    return data


def test_create_announcement_with_studio_and_photos(client):
    token = _register(client, "owner@example.com")
    _profile(client, token, "Владелец")
    photos = [
        {"url": f"/media/photo-{index}.jpg", "is_main": index == 0, "position": index}
        for index in range(10)
    ]
    response = client.post(
        "/api/announcements",
        json=_payload(photos=photos),
        headers=_auth(token),
    )
    assert response.status_code == 201, response.text
    data = response.json()
    assert data["title"] == "Светлая студия у метро"
    assert data["rental_type"] == "apartment"
    assert data["total_rooms"] == 0
    assert data["hidden"] is False
    assert len(data["photos"]) == 10
    assert data["applications_count"] == 0
    assert data["address"]["district"] == ""


def test_more_than_ten_photos_rejected(client):
    token = _register(client, "owner@example.com")
    photos = [
        {"url": f"/media/photo-{index}.jpg", "is_main": index == 0, "position": index}
        for index in range(11)
    ]
    response = client.post(
        "/api/announcements",
        json=_payload(photos=photos),
        headers=_auth(token),
    )
    assert response.status_code == 422
    assert "10" in response.json()["detail"]


def test_hidden_announcements_and_ownership(client):
    owner = _register(client, "owner@example.com")
    other = _register(client, "other@example.com")
    _profile(client, owner, "Владелец")
    _profile(client, other, "Другой")

    created = client.post(
        "/api/announcements", json=_payload(), headers=_auth(owner)
    ).json()
    announcement_id = created["id"]

    hidden = client.put(
        f"/api/announcements/{announcement_id}",
        json={"hidden": True},
        headers=_auth(owner),
    )
    assert hidden.status_code == 200, hidden.text
    assert hidden.json()["hidden"] is True

    public_list = client.get("/api/announcements", headers=_auth(other)).json()
    assert all(item["id"] != announcement_id for item in public_list)

    mine = client.get("/api/announcements/mine", headers=_auth(owner)).json()
    assert any(item["id"] == announcement_id for item in mine)
    other_mine = client.get("/api/announcements/mine", headers=_auth(other)).json()
    assert all(item["id"] != announcement_id for item in other_mine)

    assert (
        client.get(
            f"/api/announcements/{announcement_id}", headers=_auth(other)
        ).status_code
        == 404
    )
    assert (
        client.get(
            f"/api/announcements/{announcement_id}", headers=_auth(owner)
        ).status_code
        == 200
    )
    assert (
        client.put(
            f"/api/announcements/{announcement_id}",
            json={"hidden": False},
            headers=_auth(other),
        ).status_code
        == 403
    )

    visible_again = client.put(
        f"/api/announcements/{announcement_id}",
        json={"hidden": False},
        headers=_auth(owner),
    )
    assert visible_again.json()["hidden"] is False
    public_list = client.get("/api/announcements", headers=_auth(other)).json()
    assert any(item["id"] == announcement_id for item in public_list)


def test_delete_announcement_removes_files_and_rows(
    client, tmp_path, monkeypatch, session_factory
):
    monkeypatch.setattr(settings, "UPLOAD_DIR", str(tmp_path))
    token = _register(client, "owner@example.com")
    _profile(client, token, "Владелец")
    file_path = tmp_path / "room.jpg"
    file_path.write_bytes(b"fake-image")
    created = client.post(
        "/api/announcements",
        json=_payload(
            photos=[{"url": "/media/room.jpg", "is_main": True, "position": 0}]
        ),
        headers=_auth(token),
    ).json()
    announcement_id = created["id"]

    deleted = client.delete(
        f"/api/announcements/{announcement_id}", headers=_auth(token)
    )
    assert deleted.status_code == 204
    assert not file_path.exists()
    assert (
        client.get(
            f"/api/announcements/{announcement_id}", headers=_auth(token)
        ).status_code
        == 404
    )
    with session_factory() as session:
        assert (
            session.query(AnnouncementPhoto)
            .filter(AnnouncementPhoto.announcement_id == uuid.UUID(announcement_id))
            .count()
            == 0
        )


def test_update_photos_replaces_set_and_removes_old_file(
    client, tmp_path, monkeypatch
):
    monkeypatch.setattr(settings, "UPLOAD_DIR", str(tmp_path))
    old_file = tmp_path / "old.jpg"
    new_file = tmp_path / "new.jpg"
    old_file.write_bytes(b"old")
    new_file.write_bytes(b"new")
    token = _register(client, "owner@example.com")
    _profile(client, token, "Владелец")
    created = client.post(
        "/api/announcements",
        json=_payload(
            photos=[
                {"url": "/media/old.jpg", "is_main": True, "position": 0},
            ]
        ),
        headers=_auth(token),
    ).json()
    response = client.put(
        f"/api/announcements/{created['id']}",
        json={
            "title": "Новое название",
            "photos": [{"url": "/media/new.jpg", "is_main": True, "position": 0}],
        },
        headers=_auth(token),
    )
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["title"] == "Новое название"
    assert [photo["url"] for photo in data["photos"]] == ["/media/new.jpg"]
    assert not old_file.exists()
    assert new_file.exists()


def test_rental_type_filter_and_optional_district(client):
    token = _register(client, "owner@example.com")
    response = client.post(
        "/api/profiles/me",
        json={
            "first_name": "Владелец",
            "age": 25,
            "gender": "female",
            "city": "Москва",
            "metro_station": "Охотный Ряд",
        },
        headers=_auth(token),
    )
    assert response.status_code == 201, response.text
    assert response.json()["district"] == ""

    room = client.post(
        "/api/announcements",
        json=_payload(title="Комната", rental_type="room", total_rooms=2),
        headers=_auth(token),
    )
    assert room.status_code == 201, room.text
    apartment = client.post(
        "/api/announcements",
        json=_payload(title="Квартира", rental_type="apartment", total_rooms=0),
        headers=_auth(token),
    )
    assert apartment.status_code == 201, apartment.text

    rooms = client.get(
        "/api/announcements?rental_type=room", headers=_auth(token)
    ).json()
    assert {item["rental_type"] for item in rooms} == {"room"}
    apartments = client.get(
        "/api/announcements?rental_type=apartment", headers=_auth(token)
    ).json()
    assert {item["rental_type"] for item in apartments} == {"apartment"}


def test_applications_count_is_returned(client):
    owner = _register(client, "owner@example.com")
    tenant = _register(client, "tenant@example.com")
    _profile(client, owner, "Владелец")
    _profile(client, tenant, "Арендатор")
    created = client.post(
        "/api/announcements", json=_payload(), headers=_auth(owner)
    ).json()
    apply_response = client.post(
        f"/api/announcements/{created['id']}/applications",
        json={"message": "Хочу посмотреть"},
        headers=_auth(tenant),
    )
    assert apply_response.status_code == 201, apply_response.text
    mine = client.get("/api/announcements/mine", headers=_auth(owner)).json()
    item = next(entry for entry in mine if entry["id"] == created["id"])
    assert item["applications_count"] == 1
