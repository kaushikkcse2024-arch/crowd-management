"""
QR Service — validates QR codes and logs entries.
"""
from datetime import datetime

from ..extensions  import db
from ..models      import User, Entry
from ..            import config as cfg
from ..redis_client import get_redis

_r = get_redis()

QR_SEEN_PREFIX = "qr:seen:"   # key = qr:seen:<qr_code>, TTL = cooldown


class QRService:

    @staticmethod
    def validate_and_log(qr_code: str, gate_id: str = "GATE-A") -> dict:
        """
        Returns dict with keys:
          status:  "ok" | "invalid" | "expired" | "duplicate"
          user:    user dict or None
          entry:   entry dict or None
          message: human-readable string
        """
        # ── 1. Look up user ─────────────────────────────────
        user = User.query.filter_by(qr_code=qr_code).first()
        if user is None:
            return {"status": "invalid", "user": None, "entry": None,
                    "message": "QR code not recognised."}

        if not user.is_valid:
            return {"status": "expired", "user": user.to_dict(), "entry": None,
                    "message": f"QR code for {user.name} has been deactivated."}

        # ── 2. Fraud / duplicate check ───────────────────────
        redis_key = f"{QR_SEEN_PREFIX}{qr_code}"
        if _r.exists(redis_key):
            _emit_fraud_alert(user, qr_code)
            return {"status": "duplicate", "user": user.to_dict(), "entry": None,
                    "message": f"Duplicate scan for {user.name} — possible fraud."}

        # ── 3. Mark QR as recently-seen in Redis (TTL = cooldown) ──
        _r.setex(redis_key, cfg.QR_COOLDOWN_SECONDS, "1")

        # ── 4. Log entry to MySQL ────────────────────────────
        entry = Entry(user_id=user.id, gate_id=gate_id, entry_time=datetime.utcnow())
        db.session.add(entry)
        db.session.commit()

        # ── 5. Increment crowd count for gate zone in Redis ──
        zone = _gate_to_zone(gate_id)
        live = int(_r.hget(cfg.LIVE_HASH_KEY, zone) or 0) + 1
        _r.hset(cfg.LIVE_HASH_KEY, zone, live)

        return {
            "status":  "ok",
            "user":    user.to_dict(),
            "entry":   entry.to_dict(),
            "message": f"Welcome, {user.name}! Entry logged at {gate_id}.",
        }


def _gate_to_zone(gate_id: str) -> str:
    """Maps gate IDs to zones."""
    mapping = {
        "GATE-A": "ZONE-A",
        "GATE-B": "ZONE-B",
        "GATE-C": "ZONE-C",
        "GATE-D": "ZONE-D",
    }
    return mapping.get(gate_id.upper(), "ZONE-A")


def _emit_fraud_alert(user, qr_code):
    from ..services.alert_service import AlertService
    AlertService.create_alert(
        alert_type="fraud",
        message=f"Duplicate QR scan detected for {user.name} (QR: {qr_code}). Possible fraud.",
        zone=None,
    )
