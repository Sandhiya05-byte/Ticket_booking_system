from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models import Booking, BookingSeat, BookingStatus, Event, EventSeat


def _row_label(index: int) -> str:
    label = ""
    while index:
        index, remainder = divmod(index - 1, 26)
        label = chr(65 + remainder) + label
    return label


def ensure_seat_inventory(db: Session, event: Event) -> list[EventSeat]:
    lock_result = db.execute(
        update(Event)
        .where(Event.id == event.id)
        .values(updated_at=Event.updated_at)
        .execution_options(synchronize_session=False)
    )
    if lock_result.rowcount != 1:
        raise ValueError("Event disappeared while initializing seat inventory")
    db.refresh(event)

    seats = list(
        db.scalars(
            select(EventSeat)
            .where(EventSeat.event_id == event.id)
            .order_by(EventSeat.id)
        )
    )
    if seats:
        if len(seats) < event.total_seats:
            existing_labels = {seat.label for seat in seats}
            for index in range(event.total_seats):
                row = _row_label(index // 10 + 1)
                number = index % 10 + 1
                label = f"{row}{number}"
                if label not in existing_labels:
                    seats.append(
                        EventSeat(
                            event_id=event.id,
                            row_label=row,
                            seat_number=number,
                            label=label,
                        )
                    )
            db.flush()
        return seats

    for index in range(event.total_seats):
        row = _row_label(index // 10 + 1)
        number = index % 10 + 1
        seats.append(
            EventSeat(
                event_id=event.id,
                row_label=row,
                seat_number=number,
                label=f"{row}{number}",
            )
        )
    db.add_all(seats)
    db.flush()

    confirmed_bookings = list(
        db.scalars(
            select(Booking)
            .where(
                Booking.event_id == event.id,
                Booking.status == BookingStatus.CONFIRMED,
            )
            .order_by(Booking.id)
        )
    )
    next_seat = 0
    for booking in confirmed_bookings:
        for seat in seats[next_seat : next_seat + booking.quantity]:
            seat.current_booking_id = booking.id
            db.add(BookingSeat(booking_id=booking.id, seat_id=seat.id))
        next_seat += booking.quantity
    if next_seat > event.total_seats:
        raise ValueError("Confirmed bookings exceed event seat capacity")
    db.flush()
    return seats
