from datetime import datetime, timezone

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models import Booking, BookingStatus, Event


class BookingError(Exception):
    pass


def book_tickets(db: Session, user_id: int, event_id: int, quantity: int) -> Booking:
    event = db.get(Event, event_id)
    if event is None:
        raise BookingError("event_not_found")

    now = datetime.now(timezone.utc)
    start = event.start_time
    if start.tzinfo is None:
        start = start.replace(tzinfo=timezone.utc)
    if start <= now:
        raise BookingError("event_in_past")
    if quantity < 1:
        raise BookingError("invalid_quantity")

    result = db.execute(
        update(Event)
        .where(
            Event.id == event_id,
            Event.available_seats >= quantity,
        )
        .values(available_seats=Event.available_seats - quantity)
        .execution_options(synchronize_session=False)
    )
    if result.rowcount != 1:
        db.rollback()
        raise BookingError("insufficient_seats")

    db.refresh(event)
    ticket_price = event.ticket_price
    booking = Booking(
        user_id=user_id,
        event_id=event_id,
        quantity=quantity,
        ticket_price=ticket_price,
        total_price=ticket_price * quantity,
        status=BookingStatus.CONFIRMED,
    )
    db.add(booking)
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(booking)
    return booking


def list_user_bookings(db: Session, user_id: int) -> list[Booking]:
    statement = (
        select(Booking)
        .where(Booking.user_id == user_id)
        .order_by(Booking.booked_at.desc())
    )
    return list(db.scalars(statement))


def cancel_booking(db: Session, user_id: int, booking_id: int) -> Booking:
    booking = db.get(Booking, booking_id)
    if booking is None:
        raise BookingError("booking_not_found")
    if booking.user_id != user_id:
        raise BookingError("not_owner")
    if booking.status != BookingStatus.CONFIRMED:
        raise BookingError("already_cancelled")

    event = db.get(Event, booking.event_id)
    if event is None:
        raise BookingError("event_not_found")
    now = datetime.now(timezone.utc)
    start = event.start_time
    if start.tzinfo is None:
        start = start.replace(tzinfo=timezone.utc)
    if start <= now:
        raise BookingError("event_started")

    booking_update = db.execute(
        update(Booking)
        .where(
            Booking.id == booking_id,
            Booking.user_id == user_id,
            Booking.status == BookingStatus.CONFIRMED,
        )
        .values(status=BookingStatus.CANCELLED, cancelled_at=now)
        .execution_options(synchronize_session=False)
    )
    if booking_update.rowcount != 1:
        db.rollback()
        raise BookingError("already_cancelled")

    seat_update = db.execute(
        update(Event)
        .where(
            Event.id == event.id,
            Event.available_seats + booking.quantity <= Event.total_seats,
        )
        .values(available_seats=Event.available_seats + booking.quantity)
        .execution_options(synchronize_session=False)
    )
    if seat_update.rowcount != 1:
        db.rollback()
        raise BookingError("seat_restore_failed")

    try:
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(booking)
    return booking
