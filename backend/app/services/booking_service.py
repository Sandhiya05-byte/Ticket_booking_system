from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import Session

from app.models import (
    Booking,
    BookingSeat,
    BookingStatus,
    Event,
    EventSeat,
    InAppNotification,
    MockPayment,
)
from app.services.seat_service import ensure_seat_inventory


class BookingError(Exception):
    pass


def book_tickets(
    db: Session,
    user_id: int,
    event_id: int,
    quantity: int | None,
    seat_ids: list[int] | None = None,
    payment_method: str = "demo_card",
) -> Booking:
    event = db.get(Event, event_id)
    if event is None:
        raise BookingError("event_not_found")

    now = datetime.now(timezone.utc)
    start = event.start_time
    if start.tzinfo is None:
        start = start.replace(tzinfo=timezone.utc)
    if start <= now:
        raise BookingError("event_in_past")
    seats = ensure_seat_inventory(db, event)
    if seat_ids is not None:
        quantity = len(seat_ids)
    if quantity is None or quantity < 1:
        raise BookingError("invalid_quantity")

    available_seats = [seat for seat in seats if seat.current_booking_id is None]
    if seat_ids is None:
        selected_seats = available_seats[:quantity]
    else:
        selected_ids = set(seat_ids)
        selected_seats = [
            seat for seat in available_seats if seat.id in selected_ids
        ]
        if len(selected_ids) != quantity or len(selected_seats) != quantity:
            db.rollback()
            raise BookingError("seats_unavailable")

    if len(selected_seats) != quantity:
        db.rollback()
        raise BookingError("insufficient_seats")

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
    db.flush()
    seat_result = db.execute(
        update(EventSeat)
        .where(
            EventSeat.id.in_([seat.id for seat in selected_seats]),
            EventSeat.current_booking_id.is_(None),
        )
        .values(current_booking_id=booking.id)
        .execution_options(synchronize_session=False)
    )
    if seat_result.rowcount != quantity:
        db.rollback()
        raise BookingError("seats_unavailable")
    db.add_all(
        BookingSeat(booking_id=booking.id, seat_id=seat.id)
        for seat in selected_seats
    )
    db.add(
        MockPayment(
            booking_id=booking.id,
            amount=booking.total_price,
            method=payment_method,
            status="succeeded",
            reference=f"DEMO-{uuid4().hex[:16].upper()}",
        )
    )
    labels = sorted(
        (seat.label for seat in selected_seats),
        key=lambda label: (label[0], int(label[1:])),
    )
    db.add(
        InAppNotification(
            user_id=user_id,
            booking_id=booking.id,
            title="Booking confirmed",
            message=(
                f"{event.name} is booked. Seats: {', '.join(labels)}. "
                f"Demo payment of {booking.total_price} succeeded; no money was charged."
            ),
        )
    )
    try:
        db.commit()
    except (IntegrityError, OperationalError) as exc:
        db.rollback()
        raise BookingError("seats_unavailable") from exc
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

    ensure_seat_inventory(db, event)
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

    seat_release = db.execute(
        update(EventSeat)
        .where(EventSeat.current_booking_id == booking_id)
        .values(current_booking_id=None)
        .execution_options(synchronize_session=False)
    )
    if seat_release.rowcount != booking.quantity:
        db.rollback()
        raise BookingError("seat_restore_failed")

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
    db.add(
        InAppNotification(
            user_id=user_id,
            booking_id=booking_id,
            title="Booking cancelled",
            message=f"Booking #{booking_id} was cancelled and its seats are available again.",
        )
    )

    try:
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(booking)
    return booking


def list_event_seats(db: Session, event_id: int) -> list[EventSeat]:
    event = db.get(Event, event_id)
    if event is None:
        raise BookingError("event_not_found")
    seats = ensure_seat_inventory(db, event)
    db.commit()
    return seats


def list_user_notifications(db: Session, user_id: int) -> list[InAppNotification]:
    statement = (
        select(InAppNotification)
        .where(InAppNotification.user_id == user_id)
        .order_by(InAppNotification.created_at.desc(), InAppNotification.id.desc())
    )
    return list(db.scalars(statement))


def mark_notification_read(
    db: Session,
    user_id: int,
    notification_id: int,
) -> InAppNotification | None:
    notification = db.get(InAppNotification, notification_id)
    if notification is None or notification.user_id != user_id:
        return None
    notification.is_read = True
    db.commit()
    db.refresh(notification)
    return notification
