"""Made-up test accounts and sample rides. Safe to run more than once."""
from .models import Ride, User, db

USERS = [
    # username, password, name, role, phone (made-up), vehicle, plate (made-up), approved, available
    ("admin", "Admin#2026", "Test Admin", "admin", "0000000000", "", "", True, False),
    ("rider1", "Rider#2026", "Thandi (test)", "rider", "0710000001", "", "", True, False),
    ("rider2", "Rider#2026", "Mpho (test)", "rider", "0710000002", "", "", True, False),
    ("driver1", "Driver#2026", "Sipho (test)", "driver", "0720000001", "White Hilux bakkie, 4 seats", "TEST 001 L", True, True),
    ("driver2", "Driver#2026", "Lerato (test)", "driver", "0720000002", "Silver Quantum, 14 seats", "TEST 002 L", False, False),
]


def seed():
    for username, pw, name, role, phone, vehicle, plate, approved, available in USERS:
        if not User.query.filter_by(username=username).first():
            u = User(username=username, name=name, role=role, phone=phone, vehicle=vehicle,
                     plate=plate, approved=approved, available=available)
            u.set_password(pw)
            db.session.add(u)
    db.session.commit()
    if Ride.query.count() == 0:
        r1 = User.query.filter_by(username="rider1").first()
        r2 = User.query.filter_by(username="rider2").first()
        db.session.add_all([
            Ride(rider_id=r1.id, pickup="Near the tuck shop", destination="Town grocery store",
                 when="Friday 08:00", passengers=2, kind="shopping", note="Monthly groceries"),
            Ride(rider_id=r2.id, pickup="Ward 4 community hall", destination="Clinic in town",
                 when="Now", passengers=1, kind="urgent", note="Family member needs the clinic"),
        ])
        db.session.commit()
