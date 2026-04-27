"""
Central configuration for the Crowd Management System.
All values can be overridden by a .env file in the backend/ directory.
"""
import os
from dotenv import load_dotenv

load_dotenv()

# ── Database ────────────────────────────────────────────────
# Default: SQLite (zero install). Set DB_URL in .env to switch to MySQL:
#   DB_URL=mysql+pymysql://crowd_user:crowd_pass@127.0.0.1/crowd_management
#
# Use absolute path so SQLite DB always lands in the project root,
# regardless of which directory `python run.py` is called from.
_PROJECT_ROOT   = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_SQLITE_PATH    = os.path.join(_PROJECT_ROOT, "crowd_management.db")
_DB_URL_DEFAULT = f"sqlite:///{_SQLITE_PATH}"
SQLALCHEMY_DATABASE_URI = os.getenv("DB_URL", _DB_URL_DEFAULT)
SQLALCHEMY_TRACK_MODIFICATIONS = False


# ── Redis ────────────────────────────────────────────────────
REDIS_HOST  = os.getenv("REDIS_HOST",  "127.0.0.1")
REDIS_PORT  = int(os.getenv("REDIS_PORT", "6379"))
REDIS_DB    = int(os.getenv("REDIS_DB",   "0"))

# ── Crowd Thresholds (people per zone before alert) ──────────
ZONE_THRESHOLDS = {
    "ZONE-A": int(os.getenv("ZONE_A_MAX", "50")),
    "ZONE-B": int(os.getenv("ZONE_B_MAX", "40")),
    "ZONE-C": int(os.getenv("ZONE_C_MAX", "60")),
    "ZONE-D": int(os.getenv("ZONE_D_MAX", "30")),
    "DEFAULT": int(os.getenv("DEFAULT_MAX", "50")),
}

# ── Fraud Detection ──────────────────────────────────────────
# Same QR cannot scan again within this many seconds
QR_COOLDOWN_SECONDS = int(os.getenv("QR_COOLDOWN_SECONDS", "60"))

# ── Ingestion Worker ─────────────────────────────────────────
QUEUE_KEY          = "crowd:queue"      # Redis list for CV detections
LIVE_HASH_KEY      = "crowd:live"       # Redis hash zone->count
QUEUE_POLL_MS      = 500                # ms between queue drains

# ── App ──────────────────────────────────────────────────────
SECRET_KEY  = os.getenv("SECRET_KEY",  "change-me-in-production")
DEBUG       = os.getenv("FLASK_DEBUG", "true").lower() == "true"
PORT        = int(os.getenv("PORT",    "5000"))

# ── Alert stubs ──────────────────────────────────────────────
TWILIO_SID          = os.getenv("TWILIO_SID",    "")
TWILIO_TOKEN        = os.getenv("TWILIO_TOKEN",   "")
TWILIO_FROM         = os.getenv("TWILIO_FROM",    "")
ALERT_PHONE         = os.getenv("ALERT_PHONE",    "")
SMTP_HOST           = os.getenv("SMTP_HOST",      "smtp.gmail.com")
SMTP_PORT           = int(os.getenv("SMTP_PORT",  "587"))
SMTP_USER           = os.getenv("SMTP_USER",      "")
SMTP_PASS           = os.getenv("SMTP_PASS",      "")
ALERT_EMAIL         = os.getenv("ALERT_EMAIL",    "")
