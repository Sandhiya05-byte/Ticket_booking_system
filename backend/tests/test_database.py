import pytest
from datetime import datetime, timezone
from sqlalchemy import create_engine, exc
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.models import Booking, BookingStatus, Event, User, UserRole


@pytest.fixture
def session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    db = Session()
    try:
        yield db
    finally:
        db.close()
        engine.dispose()


def test_create_user_event_and_booking(session):
    user = User(
        name="Sandhiya",
        email="sandhiya@example.com",
        hashed_password="hashed-value",
        role=UserRole.USER,
    )
    event = Event(
        code="MUSIC-2026",
        name="Music Night",
        venue="Bengaluru",
        category="Music",
        start_time=datetime(2026, 12, 20, 18, tzinfo=timezone.utc),
        ticket_price=799,
        total_seats=100,
        available_seats=100,
    )
    session.add_all([user, event])
    session.flush()

    booking = Booking(
        user_id=user.id,
        event_id=event.id,
        quantity=2,
        ticket_price=event.ticket_price,
        total_price=1598,
        status=BookingStatus.CONFIRMED,
    )
    session.add(booking)
    session.commit()

    assert booking.id is not None
    assert booking.user is user
    assert booking.event is event
    assert user.bookings == [booking]
    assert event.bookings == [booking]


def test_event_code_must_be_unique(session):
    session.add_all([
        Event(code="UNIQUE-1", name="One", venue="Hall", category="Tech",
              start_time=datetime(2026, 12, 20, 18, tzinfo=timezone.utc), ticket_price=500,
              total_seats=50, available_seats=50),
        Event(code="UNIQUE-1", name="Two", venue="Hall", category="Tech",
              start_time=datetime(2026, 12, 21, 18, tzinfo=timezone.utc), ticket_price=500,
              total_seats=50, available_seats=50),
    ])

    with pytest.raises(exc.IntegrityError):
        session.commit()


def test_booking_quantity_must_be_positive(session):
    user = User(name="Test", email="test@example.com",
                hashed_password="hashed", role=UserRole.USER)
    event = Event(code="CHECK-1", name="Test", venue="Hall", category="Tech",
                  start_time=datetime(2026, 12, 20, 18, tzinfo=timezone.utc), ticket_price=500,
                  total_seats=50, available_seats=50)
    session.add_all([user, event])
    session.flush()

    session.add(Booking(
        user_id=user.id,
        event_id=event.id,
        quantity=0,
        ticket_price=500,
        total_price=0,
        status=BookingStatus.CONFIRMED,
    ))

    with pytest.raises(exc.IntegrityError):
        session.commit()
