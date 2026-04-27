"""
Alert Service — creates alerts, checks thresholds, stubs Twilio/SMTP.
"""
import smtplib
import logging
from datetime import datetime
from ..extensions import db, socketio
from ..models      import Alert
from ..            import config as cfg

log = logging.getLogger(__name__)


class AlertService:

    @staticmethod
    def create_alert(alert_type: str, message: str, zone: str = None) -> Alert:
        """Persist alert to MySQL and emit via WebSocket."""
        alert = Alert(
            type=alert_type,
            message=message,
            zone=zone,
            resolved=False,
            timestamp=datetime.utcnow(),
        )
        db.session.add(alert)
        db.session.commit()

        # Emit to dashboard in real time
        try:
            socketio.emit("alert", alert.to_dict())
        except Exception as e:
            log.warning(f"SocketIO emit failed: {e}")

        # Notification stubs
        AlertService._send_sms_stub(alert)
        AlertService._send_email_stub(alert)

        log.warning(f"[ALERT] [{alert_type.upper()}] {message}")
        return alert

    @staticmethod
    def check_threshold(zone: str, count: int):
        """Trigger overcrowd alert if count exceeds zone threshold."""
        threshold = cfg.ZONE_THRESHOLDS.get(zone, cfg.ZONE_THRESHOLDS["DEFAULT"])
        if count > threshold:
            # Avoid alert-spam: only create if no unresolved overcrowd for this zone in last 5 min
            from datetime import timedelta
            from sqlalchemy import and_
            cutoff = datetime.utcnow() - timedelta(minutes=5)
            existing = Alert.query.filter(
                and_(
                    Alert.type == "overcrowd",
                    Alert.zone == zone,
                    Alert.resolved == False,
                    Alert.timestamp >= cutoff,
                )
            ).first()
            if existing is None:
                AlertService.create_alert(
                    alert_type="overcrowd",
                    message=(
                        f"{zone} has exceeded capacity! "
                        f"Current count: {count} / Limit: {threshold}."
                    ),
                    zone=zone,
                )

    @staticmethod
    def get_unresolved() -> list:
        return [a.to_dict() for a in Alert.query.filter_by(resolved=False)
                                                   .order_by(Alert.timestamp.desc())
                                                   .limit(100).all()]

    @staticmethod
    def resolve(alert_id: int) -> bool:
        alert = Alert.query.get(alert_id)
        if alert is None:
            return False
        alert.resolved = True
        db.session.commit()
        socketio.emit("alert_resolved", {"id": alert_id})
        return True

    # ── Notification stubs ────────────────────────────────────

    @staticmethod
    def _send_sms_stub(alert: Alert):
        """Stub: replace with real Twilio call when credentials are set."""
        if cfg.TWILIO_SID and cfg.TWILIO_TOKEN and cfg.TWILIO_FROM and cfg.ALERT_PHONE:
            try:
                from twilio.rest import Client
                client = Client(cfg.TWILIO_SID, cfg.TWILIO_TOKEN)
                client.messages.create(
                    body=f"[CrowdAlert] [{alert.type}] {alert.message}",
                    from_=cfg.TWILIO_FROM,
                    to=cfg.ALERT_PHONE,
                )
                log.info("SMS alert sent via Twilio.")
            except Exception as e:
                log.error(f"Twilio SMS failed: {e}")
        else:
            log.info(f"[SMS STUB] Would send: [{alert.type}] {alert.message}")

    @staticmethod
    def _send_email_stub(alert: Alert):
        """Stub: replace with real SMTP call when credentials are set."""
        if cfg.SMTP_USER and cfg.SMTP_PASS and cfg.ALERT_EMAIL:
            try:
                with smtplib.SMTP(cfg.SMTP_HOST, cfg.SMTP_PORT) as server:
                    server.starttls()
                    server.login(cfg.SMTP_USER, cfg.SMTP_PASS)
                    subj = f"[CrowdAlert] {alert.type.upper()}"
                    body = f"Subject: {subj}\n\n{alert.message}"
                    server.sendmail(cfg.SMTP_USER, cfg.ALERT_EMAIL, body)
                log.info("Email alert sent.")
            except Exception as e:
                log.error(f"Email alert failed: {e}")
        else:
            log.info(f"[EMAIL STUB] Would send: [{alert.type}] {alert.message}")
