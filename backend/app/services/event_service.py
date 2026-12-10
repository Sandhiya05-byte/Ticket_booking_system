from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import and_, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Event


def create_event(db: Session, payload) -> Event:
    existing = db.scalar(select(Event).where(Event.code == payload.code))
    if existing is not None:
        raise ValueError("duplicate_code")

    event = Event(
        code=payload.code,
        name=payload.name,
        venue=payload.venue,
        category=payload.category,
        start_time=payload.start_time,
        end_time=payload.end_time,
        ticket_price=payload.ticket_price,
        total_seats=payload.total_seats,
        available_seats=payload.total_seats,
    )
    db.add(event)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise ValueError("duplicate_code")
    db.refresh(event)
    return event


def list_events(
    db: Session,
    search: str | None,
    venue: str | None,
    category: str | None,
    date_from: datetime | None,
    date_to: datetime | None,
    min_price: Decimal | None,
    max_price: Decimal | None,
) -> list[Event]:
    now = datetime.now(timezone.utc)
    filters = [Event.start_time >= now]

    if search:
        term = f"%{search.lower()}%"
        filters.append(or_(
            Event.name.ilike(term),
            Event.venue.ilike(term),
            Event.category.ilike(term),
        ))
    if venue:
        filters.append(Event.venue.ilike(f"%{venue.lower()}%"))
    if category:
        filters.append(Event.category.ilike(f"%{category.lower()}%"))
    if date_from:
        filters.append(Event.start_time >= date_from)
    if date_to:
        filters.append(Event.start_time <= date_to)
    if min_price is not None:
        filters.append(Event.ticket_price >= min_price)
    if max_price is not None:
        filters.append(Event.ticket_price <= max_price)

    statement = select(Event).where(and_(*filters)).order_by(Event.start_time.asc())
    return list(db.scalars(statement))


def update_event(db: Session, event: Event, payload) -> Event:
    updates = payload.model_dump(exclude_unset=True)
    if "code" in updates:
        existing = db.scalar(select(Event).where(Event.code == updates["code"], Event.id != event.id))
        if existing is not None:
            raise ValueError("duplicate_code")

    for field, value in updates.items():
        setattr(event, field, value)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise ValueError("duplicate_code")
    db.refresh(event)
    return event


def add_seats(db: Session, event: Event, additional_seats: int) -> Event:
    event.total_seats += additional_seats
    event.available_seats += additional_seats
    db.commit()
    db.refresh(event)
    return event


def delete_event(db: Session, event: Event) -> None:
    db.delete(event)
    db.commit()
