from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.database import get_db
from app.models import User
from app.schemas.bookings import BookingCreate, BookingResponse
from app.services.booking_service import (
    BookingError,
    book_tickets,
    cancel_booking,
    list_user_bookings,
)


router = APIRouter(prefix="/api/bookings", tags=["bookings"])


@router.post("", response_model=BookingResponse, status_code=status.HTTP_201_CREATED)
def create_booking(
    payload: BookingCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return book_tickets(
            db,
            current_user.id,
            payload.event_id,
            payload.quantity,
            payload.seat_ids,
            payload.payment_method,
        )
    except BookingError as exc:
        if str(exc) == "event_not_found":
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
        if str(exc) == "event_in_past":
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Past events cannot be booked")
        if str(exc) == "invalid_quantity":
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Quantity must be at least one")
        if str(exc) == "seats_unavailable":
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="One or more selected seats are no longer available")
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Not enough seats available")


@router.get("/me", response_model=list[BookingResponse])
def get_my_bookings(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return list_user_bookings(db, current_user.id)


@router.post("/{booking_id}/cancel", response_model=BookingResponse)
def cancel(
    booking_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return cancel_booking(db, current_user.id, booking_id)
    except BookingError as exc:
        message = str(exc)
        if message == "booking_not_found":
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found")
        if message == "not_owner":
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only the booking owner can cancel")
        if message == "already_cancelled":
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Booking is already cancelled")
        if message == "event_started":
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Cancellation is closed after event start")
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Cancelled tickets could not be restored")
