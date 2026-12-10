from decimal import Decimal

from pydantic import BaseModel, Field


class BookingCreate(BaseModel):
    event_id: int = Field(gt=0)
    quantity: int = Field(ge=1)


class BookingResponse(BaseModel):
    id: int
    event_id: int
    quantity: int
    ticket_price: Decimal
    total_price: Decimal
    status: str

    model_config = {"from_attributes": True}
