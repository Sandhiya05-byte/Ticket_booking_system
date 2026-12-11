from datetime import datetime, timedelta, timezone
import tempfile
import threading
from pathlib import Path


def create_user_and_token(client, db, email="booker@example.com"):
    from app.core.security import hash_password
    from app.models import User, UserRole

    user = User(
        name="Booker",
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
    assert login.status_code == 200
    return user, login.json()["access_token"]


def create_event(db, available=10, start=None):
    from app.models import Event

    event = Event(
        code=f"BOOK-{available}",
        name="Booking Test",
        venue="Hall",
        category="Test",
        start_time=start or datetime.now(timezone.utc) + timedelta(days=10),
        ticket_price=500,
        total_seats=10,
        available_seats=available,
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


def test_successful_booking_decreases_seats_and_snapshots_price(client, db):
    user, token = create_user_and_token(client, db)
    event = create_event(db)

    response = client.post(
        "/api/bookings",
        json={"event_id": event.id, "quantity": 3},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["quantity"] == 3
    assert body["ticket_price"] == "500.00"
    assert body["total_price"] == "1500.00"
    assert body["seat_labels"] == ["A1", "A2", "A3"]
    assert body["payment_method"] == "demo_card"
    assert body["payment_status"] == "succeeded"
    db.refresh(event)
    assert event.available_seats == 7


def test_booking_rejects_quantity_below_one(client, db):
    user, token = create_user_and_token(client, db)
    event = create_event(db)

    response = client.post(
        "/api/bookings",
        json={"event_id": event.id, "quantity": 0},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 422


def test_booking_rejects_more_tickets_than_available(client, db):
    user, token = create_user_and_token(client, db)
    event = create_event(db, available=2)

    response = client.post(
        "/api/bookings",
        json={"event_id": event.id, "quantity": 3},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 409
    db.refresh(event)
    assert event.available_seats == 2


def test_booking_rejects_past_event(client, db):
    user, token = create_user_and_token(client, db)
    event = create_event(
        db,
        start=datetime.now(timezone.utc) - timedelta(days=1),
    )

    response = client.post(
        "/api/bookings",
        json={"event_id": event.id, "quantity": 1},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 409
    db.refresh(event)
    assert event.available_seats == 10


def test_failed_booking_does_not_create_record(client, db):
    user, token = create_user_and_token(client, db)
    event = create_event(db, available=1)

    response = client.post(
        "/api/bookings",
        json={"event_id": event.id, "quantity": 2},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 409
    from app.models import Booking
    assert db.query(Booking).count() == 0


def test_only_one_thread_can_book_the_last_seat():
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker

    from app.database import Base
    from app.models import Event, User, UserRole
    from app.services.booking_service import BookingError, book_tickets

    with tempfile.TemporaryDirectory() as directory:
        database = Path(directory) / "concurrency.db"
        engine = create_engine(
            f"sqlite:///{database}",
            connect_args={"check_same_thread": False, "timeout": 30},
        )
        Base.metadata.create_all(engine)
        Session = sessionmaker(bind=engine)

        setup = Session()
        users = [
            User(name="One", email="one@example.com", hashed_password="x", role=UserRole.USER),
            User(name="Two", email="two@example.com", hashed_password="x", role=UserRole.USER),
        ]
        event = Event(
            code="LAST-SEAT",
            name="Concurrent",
            venue="Hall",
            category="Test",
            start_time=datetime.now(timezone.utc) + timedelta(days=1),
            ticket_price=100,
            total_seats=1,
            available_seats=1,
        )
        setup.add_all(users + [event])
        setup.commit()
        user_ids = [user.id for user in users]
        event_id = event.id
        setup.close()

        barrier = threading.Barrier(2)
        outcomes = []

        def attempt(user_id):
            session = Session()
            barrier.wait()
            try:
                book_tickets(session, user_id, event_id, 1)
                outcomes.append("success")
            except BookingError:
                outcomes.append("rejected")
            finally:
                session.close()

        threads = [
            threading.Thread(target=attempt, args=(user_id,))
            for user_id in user_ids
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()

        verify = Session()
        remaining = verify.get(Event, event_id)
        assert outcomes.count("success") == 1
        assert outcomes.count("rejected") == 1
        assert remaining.available_seats == 0
        verify.close()
        engine.dispose()
