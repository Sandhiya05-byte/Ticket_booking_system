from fastapi import FastAPI
from app.api.admin import router as admin_router
from app.api.auth import router as auth_router
from app.api.events import router as events_router
from app.api.bookings import router as bookings_router
from app.api.users import router as users_router
from app.api.notifications import router as notifications_router
from app.database import Base, engine
from app.models import models as _models
from fastapi.middleware.cors import CORSMiddleware


app = FastAPI(
    title="Event Ticket Booking API",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

Base.metadata.create_all(bind=engine)

app.include_router(auth_router)
app.include_router(users_router)
app.include_router(admin_router)
app.include_router(events_router)
app.include_router(bookings_router)
app.include_router(notifications_router)


@app.get("/health")
def health():
    return {"status": "ok"}
