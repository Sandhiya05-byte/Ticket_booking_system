from datetime import datetime, timedelta, timezone


def create_checkout_user(db, email="seat-buyer@example.com"):
    from app.core.security import hash_password
    from app.models import User, UserRole

    user = User(
        name="Seat Buyer",
        email=email,
        hashed_password=hash_password("StrongPass123"),
        role=UserRole.USER,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def checkout_token(client, email="seat-buyer@example.com"):
    response = client.post(
        "/api/auth/login",
        data={"username": email, "password": "StrongPass123"},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def create_checkout_event(db, code="SEAT-CHECKOUT"):
    from app.models import Event

    event = Event(
        code=code,
        name="Seat Checkout Event",
        venue="Main Hall",
        category="Technology",
        start_time=datetime.now(timezone.utc) + timedelta(days=14),
        ticket_price=250,
        total_seats=12,
        available_seats=12,
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


def test_seat_map_lists_available_seats(client, db):
    create_checkout_event(db)

    response = client.get("/api/events/1/seats")

    assert response.status_code == 200
    assert len(response.json()) == 12
    assert response.json()[0]["label"] == "A1"
    assert response.json()[0]["status"] == "available"


def test_seat_checkout_creates_mock_payment_and_in_app_notification(client, db):
    create_checkout_user(db)
    event = create_checkout_event(db)
    token = checkout_token(client)
    seat_map = client.get(f"/api/events/{event.id}/seats").json()
    selected_ids = [seat_map[0]["id"], seat_map[1]["id"]]

    response = client.post(
        "/api/bookings",
        json={
            "event_id": event.id,
            "seat_ids": selected_ids,
            "payment_method": "demo_upi",
        },
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 201
    booking = response.json()
    assert booking["quantity"] == 2
    assert booking["seat_labels"] == ["A1", "A2"]
    assert booking["total_price"] == "500.00"
    assert booking["payment_method"] == "demo_upi"
    assert booking["payment_status"] == "succeeded"

    from app.models import MockPayment
    db.refresh(event)
    assert event.available_seats == 10
    assert db.query(MockPayment).filter_by(booking_id=booking["id"]).count() == 1
    notifications = client.get(
        "/api/notifications/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert notifications.status_code == 200
    assert len(notifications.json()) == 1
    assert "booked" in notifications.json()[0]["message"].lower()


def test_unavailable_seat_cannot_be_booked_twice(client, db):
    create_checkout_user(db)
    event = create_checkout_event(db)
    token = checkout_token(client)
    headers = {"Authorization": f"Bearer {token}"}
    seat_id = client.get(f"/api/events/{event.id}/seats").json()[0]["id"]

    first = client.post(
        "/api/bookings",
        json={"event_id": event.id, "seat_ids": [seat_id]},
        headers=headers,
    )
    second = client.post(
        "/api/bookings",
        json={"event_id": event.id, "seat_ids": [seat_id]},
        headers=headers,
    )

    assert first.status_code == 201
    assert second.status_code == 409
    from app.models import MockPayment
    assert db.query(MockPayment).count() == 1
    seat_map = client.get(f"/api/events/{event.id}/seats").json()
    assert next(seat for seat in seat_map if seat["id"] == seat_id)["status"] == "booked"


def test_booking_history_includes_reserved_seats_and_payment(client, db):
    create_checkout_user(db)
    event = create_checkout_event(db)
    token = checkout_token(client)
    seat_id = client.get(f"/api/events/{event.id}/seats").json()[0]["id"]
    created = client.post(
        "/api/bookings",
        json={"event_id": event.id, "seat_ids": [seat_id]},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert created.status_code == 201

    history = client.get(
        "/api/bookings/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert history.status_code == 200
    assert history.json()[0]["seat_labels"] == ["A1"]
    assert history.json()[0]["payment_status"] == "succeeded"


def test_cancellation_releases_seat_and_keeps_historical_assignment(client, db):
    create_checkout_user(db)
    event = create_checkout_event(db)
    token = checkout_token(client)
    headers = {"Authorization": f"Bearer {token}"}
    seat = client.get(f"/api/events/{event.id}/seats").json()[0]
    booking = client.post(
        "/api/bookings",
        json={"event_id": event.id, "seat_ids": [seat["id"]]},
        headers=headers,
    )
    booking_id = booking.json()["id"]

    cancelled = client.post(f"/api/bookings/{booking_id}/cancel", headers=headers)

    assert cancelled.status_code == 200
    seat_map = client.get(f"/api/events/{event.id}/seats").json()
    assert next(item for item in seat_map if item["id"] == seat["id"])["status"] == "available"
    history = client.get("/api/bookings/me", headers=headers).json()
    assert history[0]["status"] == "cancelled"
    assert history[0]["seat_labels"] == ["A1"]


def test_notifications_are_private_to_the_authenticated_user(client, db):
    create_checkout_user(db, "notification-owner@example.com")
    owner_token = checkout_token(client, "notification-owner@example.com")
    event = create_checkout_event(db)
    seat_id = client.get(f"/api/events/{event.id}/seats").json()[0]["id"]
    booking = client.post(
        "/api/bookings",
        json={"event_id": event.id, "seat_ids": [seat_id]},
        headers={"Authorization": f"Bearer {owner_token}"},
    )
    assert booking.status_code == 201

    create_checkout_user(db, "notification-other@example.com")
    other_token = checkout_token(client, "notification-other@example.com")
    notifications = client.get(
        "/api/notifications/me",
        headers={"Authorization": f"Bearer {other_token}"},
    )

    assert notifications.status_code == 200
    assert notifications.json() == []


def test_notification_owner_can_mark_confirmation_read(client, db):
    create_checkout_user(db)
    event = create_checkout_event(db)
    token = checkout_token(client)
    headers = {"Authorization": f"Bearer {token}"}
    seat_id = client.get(f"/api/events/{event.id}/seats").json()[0]["id"]
    booking = client.post(
        "/api/bookings",
        json={"event_id": event.id, "seat_ids": [seat_id]},
        headers=headers,
    )
    assert booking.status_code == 201
    notification = client.get("/api/notifications/me", headers=headers).json()[0]

    response = client.patch(
        f"/api/notifications/{notification['id']}/read",
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["is_read"] is True


def test_user_cannot_mark_another_users_notification_read(client, db):
    create_checkout_user(db, "notification-owner@example.com")
    owner_token = checkout_token(client, "notification-owner@example.com")
    event = create_checkout_event(db)
    seat_id = client.get(f"/api/events/{event.id}/seats").json()[0]["id"]
    client.post(
        "/api/bookings",
        json={"event_id": event.id, "seat_ids": [seat_id]},
        headers={"Authorization": f"Bearer {owner_token}"},
    )
    notification = client.get(
        "/api/notifications/me",
        headers={"Authorization": f"Bearer {owner_token}"},
    ).json()[0]

    create_checkout_user(db, "notification-other@example.com")
    other_token = checkout_token(client, "notification-other@example.com")
    response = client.patch(
        f"/api/notifications/{notification['id']}/read",
        headers={"Authorization": f"Bearer {other_token}"},
    )

    assert response.status_code == 404


def test_seat_from_another_event_cannot_be_booked(client, db):
    create_checkout_user(db)
    first_event = create_checkout_event(db, "SEAT-EVENT-ONE")
    second_event = create_checkout_event(db, "SEAT-EVENT-TWO")
    token = checkout_token(client)
    first_seat_id = client.get(
        f"/api/events/{first_event.id}/seats"
    ).json()[0]["id"]

    response = client.post(
        "/api/bookings",
        json={"event_id": second_event.id, "seat_ids": [first_seat_id]},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 409
    db.refresh(second_event)
    assert second_event.available_seats == second_event.total_seats


def test_real_payment_methods_are_not_accepted_by_mock_checkout(client, db):
    create_checkout_user(db)
    event = create_checkout_event(db)
    token = checkout_token(client)
    seat_id = client.get(f"/api/events/{event.id}/seats").json()[0]["id"]

    response = client.post(
        "/api/bookings",
        json={
            "event_id": event.id,
            "seat_ids": [seat_id],
            "payment_method": "real_card",
        },
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 422
