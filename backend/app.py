"""
Flask application factory — Crowd Management System.
"""
import json
import eventlet
eventlet.monkey_patch()

from flask import Flask
from flask_cors import CORS

from .config     import (SQLALCHEMY_DATABASE_URI, SQLALCHEMY_TRACK_MODIFICATIONS,
                          SECRET_KEY, DEBUG, PORT, QUEUE_KEY, LIVE_HASH_KEY, QUEUE_POLL_MS)
from .extensions import db, socketio
from .services.alert_service import AlertService
from .services.crowd_service import CrowdService
from .redis_client           import get_redis


def create_app():
    app = Flask(__name__)
    CORS(app)

    # ── Config ──────────────────────────────────────────────
    app.config["SQLALCHEMY_DATABASE_URI"]        = SQLALCHEMY_DATABASE_URI
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = SQLALCHEMY_TRACK_MODIFICATIONS
    app.config["SECRET_KEY"]                     = SECRET_KEY

    # ── Extensions ──────────────────────────────────────────
    db.init_app(app)
    socketio.init_app(app)

    # ── Blueprints ──────────────────────────────────────────
    from .routes.qr_routes        import qr_bp
    from .routes.crowd_routes     import crowd_bp
    from .routes.alert_routes     import alert_bp
    from .routes.dashboard_routes import dashboard_bp

    app.register_blueprint(qr_bp,        url_prefix="/api/qr")
    app.register_blueprint(crowd_bp,     url_prefix="/api/crowd")
    app.register_blueprint(alert_bp,     url_prefix="/api/alerts")
    app.register_blueprint(dashboard_bp, url_prefix="/api/dashboard")

    # ── Create tables ────────────────────────────────────────
    with app.app_context():
        db.create_all()

    # ── Background: drain Redis queue → DB → emit WS ─────────
    _start_queue_worker(app)

    return app


def _start_queue_worker(app):
    """Drains crowd:queue every 500 ms; writes DB + updates Redis hash + emits WS."""
    r = get_redis()

    def _worker():
        while True:
            eventlet.sleep(QUEUE_POLL_MS / 1000)
            try:
                # drain up to 50 items at once
                pipe = r.pipeline()
                for _ in range(50):
                    pipe.lpop(QUEUE_KEY)
                results = pipe.execute()

                with app.app_context():
                    for raw in results:
                        if raw is None:
                            break
                        try:
                            payload = json.loads(raw)
                            zone    = payload.get("zone", "ZONE-A")
                            count   = int(payload.get("count", 0))

                            # Write to MySQL
                            CrowdService.record(zone, count)

                            # Update Redis live hash
                            r.hset(LIVE_HASH_KEY, zone, count)

                            # Emit WebSocket event to dashboard
                            live_counts = r.hgetall(LIVE_HASH_KEY)
                            socketio.emit("crowd_update", {
                                "zone": zone,
                                "count": count,
                                "all":  {k: int(v) for k, v in live_counts.items()}
                            })

                            # Check threshold alerts
                            AlertService.check_threshold(zone, count)

                        except Exception as exc:
                            print(f"[queue_worker] Error processing item: {exc}")
            except Exception as exc:
                print(f"[queue_worker] Redis error: {exc}")

    eventlet.spawn(_worker)


def _seed_demo_users():
    """Insert demo users into SQLite on first run if table is empty."""
    from .models import User
    if User.query.count() > 0:
        return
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
    print("[seed] 10 demo users inserted.")


# ── Entry point ──────────────────────────────────────────────
if __name__ == "__main__":
    app = create_app()
    socketio.run(app, host="0.0.0.0", port=PORT, debug=DEBUG)
