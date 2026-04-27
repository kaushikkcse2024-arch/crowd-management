"""
QR Routes — scan and entry log endpoints.
"""
from flask import Blueprint, request, jsonify
from ..services.qr_service import QRService
from ..models import Entry

qr_bp = Blueprint("qr", __name__)


@qr_bp.route("/scan", methods=["POST"])
def scan_qr():
    """
    POST /api/qr/scan
    Body: { "qr_code": "QR-ALICE-001", "gate_id": "GATE-A" }
    """
    data    = request.get_json(force=True) or {}
    qr_code = data.get("qr_code", "").strip()
    gate_id = data.get("gate_id", "GATE-A").strip()

    if not qr_code:
        return jsonify({"error": "qr_code is required"}), 400

    result = QRService.validate_and_log(qr_code, gate_id)

    status_code = 200 if result["status"] == "ok" else 422
    return jsonify(result), status_code


@qr_bp.route("/entries", methods=["GET"])
def get_entries():
    """
    GET /api/qr/entries?page=1&per_page=50
    Returns paginated entry log.
    """
    page     = int(request.args.get("page",     1))
    per_page = int(request.args.get("per_page", 50))
    pag      = Entry.query.order_by(Entry.entry_time.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    return jsonify({
        "entries":  [e.to_dict() for e in pag.items],
        "total":    pag.total,
        "page":     pag.page,
        "pages":    pag.pages,
    })
