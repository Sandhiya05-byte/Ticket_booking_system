from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.database import get_db
from app.models import User
from app.schemas.bookings import BookingCreate, BookingResponse
from app.services.booking_service import BookingError, book_tickets


router = APIRouter(prefix="/api/bookings", tags=["bookings"])


@router.post("", response_model=BookingResponse, status_code=status.HTTP_201_CREATED)
def create_booking(
    payload: BookingCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return book_tickets(db, current_user.id, payload.event_id, payload.quantity)
    except BookingError as exc:
        if str(exc) == "event_not_found":
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
        if str(exc) == "event_in_past":
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Past events cannot be booked")
        if str(exc) == "invalid_quantity":
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Quantity must be at least one")
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Not enough seats available")
