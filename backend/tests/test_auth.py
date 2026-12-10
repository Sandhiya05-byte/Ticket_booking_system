from fastapi.testclient import TestClient


def register(client: TestClient, email="user@example.com", role: str | None = None):
    payload = {
        "name": "Test User",
        "email": email,
        "password": "StrongPass123",
    }
    if role is not None:
        payload["role"] = role
    return client.post("/api/auth/register", json=payload)


def login(client: TestClient, email="user@example.com", password="StrongPass123"):
    return client.post(
        "/api/auth/login",
        data={"username": email, "password": password},
    )


def test_register_hashes_password_and_returns_public_user(client, db):
    response = register(client)

    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "user@example.com"
    assert body["role"] == "user"
    assert "password" not in body
    assert "hashed_password" not in body

    from app.models import User
    user = db.query(User).filter_by(email="user@example.com").one()
    assert user.hashed_password != "StrongPass123"
    assert len(user.hashed_password) > 20


def test_duplicate_email_is_rejected(client):
    assert register(client).status_code == 201
    response = register(client)

    assert response.status_code == 409


def test_login_returns_jwt_for_valid_credentials(client):
    assert register(client).status_code == 201
    response = login(client)

    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    assert isinstance(response.json()["access_token"], str)
    assert len(response.json()["access_token"]) > 20


def test_login_rejects_wrong_password(client):
    assert register(client).status_code == 201

    response = login(client, password="WrongPassword123")

    assert response.status_code == 401


def test_me_requires_authentication(client):
    response = client.get("/api/users/me")

    assert response.status_code == 401


def test_me_returns_authenticated_user(client):
    assert register(client).status_code == 201
    token = login(client).json()["access_token"]

    response = client.get(
        "/api/users/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json()["email"] == "user@example.com"


def test_admin_endpoint_rejects_normal_user(client):
    assert register(client).status_code == 201
    token = login(client).json()["access_token"]

    response = client.get(
        "/api/admin/check",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 403


def test_admin_endpoint_accepts_admin_user(client, db):
    from app.models import User, UserRole
    user = User(
        name="Admin",
        email="admin@example.com",
        hashed_password="unused",
        role=UserRole.ADMIN,
    )
    db.add(user)
    db.commit()

    from app.core.security import hash_password
    user.hashed_password = hash_password("AdminPass123")
    db.commit()

    response = login(client, "admin@example.com", "AdminPass123")
    assert response.status_code == 200
    token = response.json()["access_token"]

    result = client.get(
        "/api/admin/check",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert result.status_code == 200
