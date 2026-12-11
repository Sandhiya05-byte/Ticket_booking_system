from datetime import datetime
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.api.dependencies import require_admin
from app.database import get_db
from app.models import Event, User
from app.schemas.events import (
    AddSeatsRequest,
    EventCreate,
    EventResponse,
    EventUpdate,
)
from app.schemas.bookings import EventSeatResponse
from app.services.booking_service import BookingError, list_event_seats
from app.services.event_service import add_seats, create_event, delete_event, list_events, update_event


router = APIRouter(prefix="/api/events", tags=["events"])


@router.get("/{event_id}/seats", response_model=list[EventSeatResponse])
def get_seats(event_id: int, db: Session = Depends(get_db)):
    try:
        seats = list_event_seats(db, event_id)
    except BookingError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    return [
        {
            "id": seat.id,
            "label": seat.label,
            "row_label": seat.row_label,
            "seat_number": seat.seat_number,
            "status": "booked" if seat.current_booking_id is not None else "available",
        }
        for seat in seats
    ]


@router.post("", response_model=EventResponse, status_code=status.HTTP_201_CREATED)
def create(
    payload: EventCreate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    try:
        return create_event(db, payload)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Event code already exists")


@router.get("", response_model=list[EventResponse])
def search(
    search: str | None = None,
    venue: str | None = None,
    category: str | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    min_price: Decimal | None = Query(default=None, ge=0),
    max_price: Decimal | None = Query(default=None, ge=0),
    db: Session = Depends(get_db),
):
    if min_price is not None and max_price is not None and min_price > max_price:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Invalid price range")
    return list_events(db, search, venue, category, date_from, date_to, min_price, max_price)


@router.patch("/{event_id}", response_model=EventResponse)
def update(
    event_id: int,
    payload: EventUpdate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    event = db.get(Event, event_id)
    if event is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    try:
        return update_event(db, event, payload)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Event code already exists")


@router.post("/{event_id}/seats", response_model=EventResponse)
def seats(
    event_id: int,
    payload: AddSeatsRequest,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    event = db.get(Event, event_id)
    if event is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    return add_seats(db, event, payload.additional_seats)


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete(
    event_id: int,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    event = db.get(Event, event_id)
    if event is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    delete_event(db, event)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
