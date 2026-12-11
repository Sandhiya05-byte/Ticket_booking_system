from datetime import datetime, timedelta, timezone

from app.core.security import hash_password
from app.database import Base, engine, SessionLocal
from app.models import Event, User, UserRole


Base.metadata.create_all(bind=engine)

db = SessionLocal()
try:
    admin = db.query(User).filter_by(email="admin@example.com").first()
    if admin is None:
        admin = User(
            name="Demo Admin",
            email="admin@example.com",
            hashed_password=hash_password("AdminPass123"),
            role=UserRole.ADMIN,
        )
        db.add(admin)
    else:
        admin.role = UserRole.ADMIN
        admin.hashed_password = hash_password("AdminPass123")

    user = db.query(User).filter_by(email="user@example.com").first()
    if user is None:
        user = User(
            name="Demo User",
            email="user@example.com",
            hashed_password=hash_password("UserPass123"),
            role=UserRole.USER,
        )
        db.add(user)
    else:
        user.role = UserRole.USER
        user.hashed_password = hash_password("UserPass123")

    seed_events = [
        {
            "code": "TECH-2026",
            "name": "AI Technology Summit",
            "venue": "Bengaluru",
            "category": "Technology",
            "ticket_price": 799.50,
            "total_seats": 100,
            "days": 9,
        },
        {
            "code": "MUSIC-2026",
            "name": "Indie Music Night",
            "venue": "Pune",
            "category": "Music",
            "ticket_price": 499.00,
            "total_seats": 80,
            "days": 14,
        },
        {
            "code": "ART-2026",
            "name": "Modern Art Exhibition",
            "venue": "Mumbai",
            "category": "Arts",
            "ticket_price": 299.00,
            "total_seats": 120,
            "days": 21,
        },
    ]

    for item in seed_events:
        event = db.query(Event).filter_by(code=item["code"]).first()
        start_time = datetime.now(timezone.utc) + timedelta(days=item["days"])
        if event is None:
            event = Event(
                code=item["code"],
                name=item["name"],
                venue=item["venue"],
                category=item["category"],
                start_time=start_time,
                ticket_price=item["ticket_price"],
                total_seats=item["total_seats"],
                available_seats=item["total_seats"],
            )
            db.add(event)

    db.commit()
finally:
    db.close()

print("Seed complete")
print("Admin: admin@example.com / AdminPass123")
print("User:  user@example.com / UserPass123")
