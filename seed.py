"""
seed.py — Standalone script to seed demo users into the database.
Run once after first launch if the QR scanner shows 'not recognised'.

Usage:
    python seed.py
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from backend.app import create_app
from backend.extensions import db
from backend.models import User

app = create_app()

with app.app_context():
    existing = User.query.count()
    if existing > 0:
        print(f"✅  Database already has {existing} users — no seed needed.")
        sys.exit(0)

    demos = [
        ("Alice Sharma",  "alice@demo.com",  "QR-ALICE-001",  True),
        ("Bob Verma",     "bob@demo.com",    "QR-BOB-002",    True),
        ("Carol Nair",    "carol@demo.com",  "QR-CAROL-003",  True),
        ("Dave Singh",    "dave@demo.com",   "QR-DAVE-004",   False),
        ("Eve Menon",     "eve@demo.com",    "QR-EVE-005",    True),
        ("Frank Iyer",    "frank@demo.com",  "QR-FRANK-006",  True),
        ("Grace Pillai",  "grace@demo.com",  "QR-GRACE-007",  True),
        ("Hema Reddy",    "hema@demo.com",   "QR-HEMA-008",   True),
        ("Ivan Patel",    "ivan@demo.com",   "QR-IVAN-009",   True),
        ("Julia Rao",     "julia@demo.com",  "QR-JULIA-010",  True),
    ]
    for name, email, qr, valid in demos:
        db.session.add(User(name=name, email=email, qr_code=qr, is_valid=valid))
    db.session.commit()
    print(f"✅  Seeded {User.query.count()} demo users successfully.")
    print("\nDemo QR codes:")
    for u in User.query.all():
        status = "✅ valid" if u.is_valid else "❌ deactivated"
        print(f"  {u.qr_code:20s}  {u.name}  ({status})")
