from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, model_validator


class BookingCreate(BaseModel):
    event_id: int = Field(gt=0)
    quantity: int | None = Field(default=None, ge=1)
    seat_ids: list[int] | None = Field(default=None, min_length=1)
    payment_method: Literal["demo_card", "demo_upi"] = "demo_card"

    @model_validator(mode="after")
    def validate_booking_selection(self):
        if self.quantity is None and not self.seat_ids:
            raise ValueError("Provide quantity or select at least one seat")
        if self.seat_ids is not None:
            if len(set(self.seat_ids)) != len(self.seat_ids):
                raise ValueError("A seat may only be selected once")
            if self.quantity is not None and self.quantity != len(self.seat_ids):
                raise ValueError("Quantity must match the number of selected seats")
        return self


class BookingResponse(BaseModel):
    id: int
    event_id: int
    quantity: int
    ticket_price: Decimal
    total_price: Decimal
    status: str
    seat_labels: list[str] = Field(default_factory=list)
    payment_method: str | None = None
    payment_status: str | None = None

    model_config = {"from_attributes": True}


class EventSeatResponse(BaseModel):
    id: int
    label: str
    row_label: str
    seat_number: int
    status: Literal["available", "booked"]


class NotificationResponse(BaseModel):
    id: int
    booking_id: int | None
    title: str
    message: str
    is_read: bool
    created_at: datetime

    model_config = {"from_attributes": True}
