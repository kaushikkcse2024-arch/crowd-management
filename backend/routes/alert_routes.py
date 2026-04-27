"""
Alert Routes — list, resolve, and create alerts.
"""
from flask import Blueprint, request, jsonify
from ..services.alert_service import AlertService

alert_bp = Blueprint("alerts", __name__)


@alert_bp.route("/", methods=["GET"])
def list_alerts():
    """GET /api/alerts/ — returns all unresolved alerts."""
    return jsonify({"alerts": AlertService.get_unresolved()})


@alert_bp.route("/resolve/<int:alert_id>", methods=["POST"])
def resolve_alert(alert_id):
    """POST /api/alerts/resolve/<id> — mark alert as resolved."""
    ok = AlertService.resolve(alert_id)
    if ok:
        return jsonify({"resolved": True, "id": alert_id})
    return jsonify({"error": "Alert not found"}), 404


@alert_bp.route("/create", methods=["POST"])
def create_alert():
    """
    POST /api/alerts/create — manually create an alert (testing / emergency).
    Body: { "type": "emergency", "message": "Fire alarm!", "zone": "ZONE-A" }
    """
    data = request.get_json(force=True) or {}
    t    = data.get("type",    "emergency")
    msg  = data.get("message", "Manual alert.")
    zone = data.get("zone",    None)

    if t not in ("overcrowd", "fraud", "emergency", "camera_fail"):
        return jsonify({"error": "Invalid alert type"}), 400

    alert = AlertService.create_alert(t, msg, zone)
    return jsonify(alert.to_dict()), 201
