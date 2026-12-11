from datetime import datetime, timedelta, timezone


def make_admin(db):
    from app.core.security import hash_password
    from app.models import User, UserRole

    admin = User(
        name="Admin",
        email="events-admin@example.com",
        hashed_password=hash_password("AdminPass123"),
        role=UserRole.ADMIN,
    )
    db.add(admin)
    db.commit()
    db.refresh(admin)
    return admin


def admin_token(client, db):
    make_admin(db)
    response = client.post(
        "/api/auth/login",
        data={"username": "events-admin@example.com", "password": "AdminPass123"},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def event_payload(code="TECH-001", name="Tech Conference", venue="Bengaluru"):
    start = datetime.now(timezone.utc) + timedelta(days=30)
    return {
        "code": code,
        "name": name,
        "venue": venue,
        "category": "Technology",
        "start_time": start.isoformat(),
        "ticket_price": "799.50",
        "total_seats": 100,
    }


def test_admin_can_create_event(client, db):
    token = admin_token(client, db)

    response = client.post(
        "/api/events",
        json=event_payload(),
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["code"] == "TECH-001"
    assert body["available_seats"] == 100


def test_normal_user_cannot_create_event(client, db):
    from fastapi.testclient import TestClient

    response = client.post(
        "/api/auth/register",
        json={"name": "User", "email": "event-user@example.com", "password": "StrongPass123"},
    )
    assert response.status_code == 201
    login = client.post(
        "/api/auth/login",
        data={"username": "event-user@example.com", "password": "StrongPass123"},
    )

    result = client.post(
        "/api/events",
        json=event_payload(),
        headers={"Authorization": f"Bearer {login.json()['access_token']}"},
    )
    assert result.status_code == 403


def test_duplicate_event_code_is_rejected(client, db):
    token = admin_token(client, db)
    headers = {"Authorization": f"Bearer {token}"}
    assert client.post("/api/events", json=event_payload(), headers=headers).status_code == 201

    response = client.post(
        "/api/events",
        json=event_payload(name="Another Event"),
        headers=headers,
    )
    assert response.status_code == 409


def test_list_searches_and_filters_events(client, db):
    token = admin_token(client, db)
    headers = {"Authorization": f"Bearer {token}"}
    assert client.post("/api/events", json=event_payload("MUSIC-1", "Indie Night", "Pune"), headers=headers).status_code == 201
    assert client.post("/api/events", json=event_payload("TECH-2", "Python Summit", "Bengaluru"), headers=headers).status_code == 201

    search = client.get("/api/events", params={"search": "python", "venue": "Bengaluru"})
    assert search.status_code == 200
    assert [item["code"] for item in search.json()] == ["TECH-2"]

    category = client.get("/api/events", params={"category": "technology"})
    assert category.status_code == 200
    assert len(category.json()) == 2


def test_admin_can_update_event(client, db):
    token = admin_token(client, db)
    headers = {"Authorization": f"Bearer {token}"}
    created = client.post("/api/events", json=event_payload(), headers=headers)
    event_id = created.json()["id"]

    response = client.patch(
        f"/api/events/{event_id}",
        json={"name": "Updated Conference", "ticket_price": "899.00"},
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Updated Conference"


def test_admin_can_add_seats(client, db):
    token = admin_token(client, db)
    headers = {"Authorization": f"Bearer {token}"}
    created = client.post("/api/events", json=event_payload(), headers=headers)
    event_id = created.json()["id"]

    response = client.post(
        f"/api/events/{event_id}/seats",
        json={"additional_seats": 25},
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["total_seats"] == 125
    assert response.json()["available_seats"] == 125


def test_admin_can_delete_event(client, db):
    token = admin_token(client, db)
    headers = {"Authorization": f"Bearer {token}"}
    created = client.post("/api/events", json=event_payload(), headers=headers)

    response = client.delete(f"/api/events/{created.json()['id']}", headers=headers)

    assert response.status_code == 204
    assert client.get("/api/events").json() == []


def test_admin_can_delete_event_with_unbooked_seat_inventory(client, db):
    token = admin_token(client, db)
    headers = {"Authorization": f"Bearer {token}"}
    created = client.post("/api/events", json=event_payload(), headers=headers)
    event_id = created.json()["id"]
    assert client.get(f"/api/events/{event_id}/seats").status_code == 200

    response = client.delete(f"/api/events/{event_id}", headers=headers)

    assert response.status_code == 204


def test_event_cannot_start_in_the_past(client, db):
    token = admin_token(client, db)
    payload = event_payload()
    payload["start_time"] = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()

    response = client.post(
        "/api/events",
        json=payload,
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 422


def test_event_end_time_must_follow_start_time(client, db):
    token = admin_token(client, db)
    payload = event_payload()
    payload["end_time"] = (
        datetime.fromisoformat(payload["start_time"]) - timedelta(hours=1)
    ).isoformat()

    response = client.post(
        "/api/events",
        json=payload,
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 422
