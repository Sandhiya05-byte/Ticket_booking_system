from datetime import datetime, timezone

from sqlalchemy import update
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
