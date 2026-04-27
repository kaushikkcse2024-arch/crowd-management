"""
Crowd Routes — live counts and historical data.
"""
from flask import Blueprint, request, jsonify

from ..services.crowd_service import CrowdService
from ..                       import config as cfg
from ..redis_client           import get_redis

crowd_bp = Blueprint("crowd", __name__)

_r = get_redis()


@crowd_bp.route("/live", methods=["GET"])
def live_counts():
    """GET /api/crowd/live — returns current count per zone from Redis."""
    try:
        data = _r.hgetall(cfg.LIVE_HASH_KEY)
        counts = {k: int(v) for k, v in data.items()}
    except Exception:
        # Fallback to MySQL if Redis unavailable
        counts = CrowdService.latest_per_zone()

    # Ensure all 4 zones present
    for z in ["ZONE-A", "ZONE-B", "ZONE-C", "ZONE-D"]:
        counts.setdefault(z, 0)

    thresholds = cfg.ZONE_THRESHOLDS
    payload = []
    for zone, count in sorted(counts.items()):
        limit = thresholds.get(zone, thresholds["DEFAULT"])
        payload.append({
            "zone":       zone,
            "count":      count,
            "limit":      limit,
            "pct":        round(count / limit * 100, 1) if limit else 0,
            "status":     "danger" if count > limit * 0.9 else
                          "warning" if count > limit * 0.7 else "ok",
        })
    return jsonify({"zones": payload})


@crowd_bp.route("/history", methods=["GET"])
def history():
    """
    GET /api/crowd/history?zone=ZONE-A&hours=1
    Returns time-series crowd data.
    """
    zone  = request.args.get("zone",  None)
    hours = int(request.args.get("hours", 1))
    data  = CrowdService.history(zone=zone, hours=hours)
    return jsonify({"history": data, "zone": zone, "hours": hours})


@crowd_bp.route("/push", methods=["POST"])
def push_reading():
    """
    POST /api/crowd/push — manually push a crowd reading (for testing).
    Body: { "zone": "ZONE-A", "count": 25 }
    """
    data  = request.get_json(force=True) or {}
    zone  = data.get("zone",  "ZONE-A")
    count = int(data.get("count", 0))

    import json
    _r.rpush(cfg.QUEUE_KEY, json.dumps({"zone": zone, "count": count}))
    return jsonify({"queued": True, "zone": zone, "count": count})
