"""
Dashboard Routes — health check + stats summary.
"""
from flask import Blueprint, jsonify

from ..services.crowd_service import CrowdService
from ..services.alert_service import AlertService
from ..models import Entry, User
from ..       import config as cfg
from ..redis_client import get_redis

dashboard_bp = Blueprint("dashboard", __name__)

_r = get_redis()


@dashboard_bp.route("/stats", methods=["GET"])
def stats():
    """GET /api/dashboard/stats — summary stats for the command centre."""
    try:
        live_data = _r.hgetall(cfg.LIVE_HASH_KEY)
        total_live = sum(int(v) for v in live_data.values())
    except Exception:
        total_live = 0

    total_entries = Entry.query.count()
    total_users   = User.query.filter_by(is_valid=True).count()
    unresolved_alerts = len(AlertService.get_unresolved())

    return jsonify({
        "total_live":        total_live,
        "total_entries":     total_entries,
        "total_valid_users": total_users,
        "unresolved_alerts": unresolved_alerts,
    })


@dashboard_bp.route("/health", methods=["GET"])
def health():
    """GET /api/dashboard/health — liveness probe."""
    redis_ok = False
    try:
        _r.ping()
        redis_ok = True
    except Exception:
        pass

    return jsonify({
        "status": "ok",
        "redis":  redis_ok,
    })
