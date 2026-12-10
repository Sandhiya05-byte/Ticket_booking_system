from datetime import datetime, timezone
from decimal import Decimal

from pydantic import BaseModel, Field, model_validator


class EventCreate(BaseModel):
    code: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=1, max_length=200)
    venue: str = Field(min_length=1, max_length=200)
    category: str = Field(min_length=1, max_length=100)
    start_time: datetime
    end_time: datetime | None = None
    ticket_price: Decimal = Field(ge=0)
    total_seats: int = Field(ge=0)

    @model_validator(mode="after")
    def validate_dates(self):
        now = datetime.now(timezone.utc)
        start = self.start_time
        if start.tzinfo is None:
            start = start.replace(tzinfo=timezone.utc)
        if start < now:
            raise ValueError("Event start time cannot be in the past")
        if self.end_time is not None:
            end = self.end_time
            if end.tzinfo is None:
                end = end.replace(tzinfo=timezone.utc)
            if end <= start:
                raise ValueError("Event end time must be after start time")
        return self


class EventUpdate(BaseModel):
    code: str | None = Field(default=None, min_length=1, max_length=50)
    name: str | None = Field(default=None, min_length=1, max_length=200)
    venue: str | None = Field(default=None, min_length=1, max_length=200)
    category: str | None = Field(default=None, min_length=1, max_length=100)
    start_time: datetime | None = None
    end_time: datetime | None = None
    ticket_price: Decimal | None = Field(default=None, ge=0)


class AddSeatsRequest(BaseModel):
    additional_seats: int = Field(ge=1)


class EventResponse(BaseModel):
    id: int
    code: str
    name: str
    venue: str
    category: str
    start_time: datetime
    end_time: datetime | None
    ticket_price: Decimal
    total_seats: int
    available_seats: int

    model_config = {"from_attributes": True}
