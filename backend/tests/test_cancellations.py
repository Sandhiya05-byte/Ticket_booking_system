from datetime import datetime, timedelta, timezone


def register_and_login(client, db, email):
    from app.core.security import hash_password
    from app.models import User, UserRole

    user = User(
        name="Owner",
        email=email,
        hashed_password=hash_password("StrongPass123"),
        role=UserRole.USER,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    login = client.post(
        "/api/auth/login",
        data={"username": email, "password": "StrongPass123"},
    )
    return user, login.json()["access_token"]


def create_future_event(db, code="CANCEL-1"):
    from app.models import Event

    event = Event(
        code=code,
        name="Cancelable",
        venue="Hall",
        category="Test",
        start_time=datetime.now(timezone.utc) + timedelta(days=2),
        ticket_price=250,
        total_seats=10,
        available_seats=10,
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


def test_owner_can_view_booking_history(client, db):
    user, token = register_and_login(client, db, "history@example.com")
    event = create_future_event(db)
    booked = client.post(
        "/api/bookings",
        json={"event_id": event.id, "quantity": 2},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert booked.status_code == 201

    response = client.get(
        "/api/bookings/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["quantity"] == 2


def test_owner_can_cancel_once_and_seats_return(client, db):
    user, token = register_and_login(client, db, "cancel@example.com")
    event = create_future_event(db)
    booked = client.post(
        "/api/bookings",
        json={"event_id": event.id, "quantity": 3},
        headers={"Authorization": f"Bearer {token}"},
    )
    booking_id = booked.json()["id"]

    response = client.post(
        f"/api/bookings/{booking_id}/cancel",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "cancelled"
    db.refresh(event)
    assert event.available_seats == 10


def test_duplicate_cancellation_is_rejected(client, db):
    user, token = register_and_login(client, db, "double@example.com")
    event = create_future_event(db)
    booked = client.post(
        "/api/bookings",
        json={"event_id": event.id, "quantity": 1},
        headers={"Authorization": f"Bearer {token}"},
    )
    booking_id = booked.json()["id"]
    headers = {"Authorization": f"Bearer {token}"}
    assert client.post(f"/api/bookings/{booking_id}/cancel", headers=headers).status_code == 200

    response = client.post(f"/api/bookings/{booking_id}/cancel", headers=headers)

    assert response.status_code == 409


def test_user_cannot_cancel_another_users_booking(client, db):
    owner, owner_token = register_and_login(client, db, "owner@example.com")
    event = create_future_event(db)
    booked = client.post(
        "/api/bookings",
        json={"event_id": event.id, "quantity": 1},
        headers={"Authorization": f"Bearer {owner_token}"},
    )
    booking_id = booked.json()["id"]

    other, other_token = register_and_login(client, db, "other@example.com")
    response = client.post(
        f"/api/bookings/{booking_id}/cancel",
        headers={"Authorization": f"Bearer {other_token}"},
    )

    assert response.status_code == 403


def test_cancellation_after_event_start_is_rejected(client, db):
    user, token = register_and_login(client, db, "late@example.com")
    from app.models import Event

    event = Event(
        code="PAST-CANCEL",
        name="Started",
        venue="Hall",
        category="Test",
        start_time=datetime.now(timezone.utc) - timedelta(hours=1),
        ticket_price=250,
        total_seats=10,
        available_seats=9,
    )
    db.add(event)
    db.commit()
    db.refresh(event)

    from app.models import Booking, BookingStatus
    booking = Booking(
        user_id=user.id,
        event_id=event.id,
        quantity=1,
        ticket_price=250,
        total_price=250,
        status=BookingStatus.CONFIRMED,
    )
    db.add(booking)
    db.commit()
    db.refresh(booking)

    response = client.post(
        f"/api/bookings/{booking.id}/cancel",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 409
    db.refresh(event)
    assert event.available_seats == 9
