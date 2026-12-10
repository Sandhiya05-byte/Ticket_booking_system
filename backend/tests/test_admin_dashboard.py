from datetime import datetime, timedelta, timezone


def test_admin_dashboard_returns_metrics(client, db):
    from app.core.security import hash_password
    from app.models import Booking, BookingStatus, Event, User, UserRole

    admin = User(
        name="Admin",
        email="dashboard-admin@example.com",
        hashed_password=hash_password("AdminPass123"),
        role=UserRole.ADMIN,
    )
    user = User(
        name="User",
        email="dashboard-user@example.com",
        hashed_password=hash_password("StrongPass123"),
        role=UserRole.USER,
    )
    event = Event(
        code="DASH-1",
        name="Dashboard",
        venue="Hall",
        category="Test",
        start_time=datetime.now(timezone.utc) + timedelta(days=5),
        ticket_price=100,
        total_seats=10,
        available_seats=7,
    )
    db.add_all([admin, user, event])
    db.flush()
    db.add(Booking(
        user_id=user.id,
        event_id=event.id,
        quantity=3,
        ticket_price=100,
        total_price=300,
        status=BookingStatus.CONFIRMED,
    ))
    db.commit()

    login = client.post(
        "/api/auth/login",
        data={"username": "dashboard-admin@example.com", "password": "AdminPass123"},
    )
    response = client.get(
        "/api/admin/dashboard",
        headers={"Authorization": f"Bearer {login.json()['access_token']}"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["total_events"] == 1
    assert body["upcoming_events"] == 1
    assert body["confirmed_bookings"] == 1
    assert body["tickets_sold"] == 3
    assert body["confirmed_revenue"] == "300.00"


def test_admin_dashboard_rejects_normal_user(client, db):
    from app.core.security import hash_password
    from app.models import User, UserRole

    user = User(
        name="User",
        email="dashboard-normal@example.com",
        hashed_password=hash_password("StrongPass123"),
        role=UserRole.USER,
    )
    db.add(user)
    db.commit()
    login = client.post(
        "/api/auth/login",
        data={"username": "dashboard-normal@example.com", "password": "StrongPass123"},
    )

    response = client.get(
        "/api/admin/dashboard",
        headers={"Authorization": f"Bearer {login.json()['access_token']}"},
    )

    assert response.status_code == 403
