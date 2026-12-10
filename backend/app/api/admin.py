from fastapi import APIRouter, Depends
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.dependencies import require_admin
from app.database import get_db
from app.models import Booking, BookingStatus, Event, User


router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.get("/check")
def admin_check(admin: User = Depends(require_admin)):
    return {"status": "ok", "admin": admin.email}


@router.get("/dashboard")
def dashboard(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    total_events = db.scalar(select(func.count(Event.id))) or 0
    upcoming_events = db.scalar(
        select(func.count(Event.id)).where(Event.start_time >= datetime.now(timezone.utc))
    ) or 0
    confirmed_bookings = db.scalar(
        select(func.count(Booking.id)).where(Booking.status == BookingStatus.CONFIRMED)
    ) or 0
    tickets_sold = db.scalar(
        select(func.coalesce(func.sum(Booking.quantity), 0)).where(
            Booking.status == BookingStatus.CONFIRMED
        )
    ) or 0
    revenue = db.scalar(
        select(func.coalesce(func.sum(Booking.total_price), 0)).where(
            Booking.status == BookingStatus.CONFIRMED
        )
    ) or Decimal("0")
    formatted_revenue = Decimal(str(revenue)).quantize(Decimal("0.01"))

    return {
        "total_events": total_events,
        "upcoming_events": upcoming_events,
        "confirmed_bookings": confirmed_bookings,
        "tickets_sold": tickets_sold,
        "confirmed_revenue": f"{formatted_revenue:.2f}",
    }
