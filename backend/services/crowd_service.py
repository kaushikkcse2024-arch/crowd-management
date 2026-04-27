"""
Crowd Service — writes crowd data to MySQL and reads history.
"""
from datetime import datetime, timedelta
from ..extensions import db
from ..models      import CrowdData


class CrowdService:

    @staticmethod
    def record(zone: str, count: int) -> CrowdData:
        """Persist a crowd reading to MySQL."""
        row = CrowdData(zone=zone, count=count, timestamp=datetime.utcnow())
        db.session.add(row)
        db.session.commit()
        return row

    @staticmethod
    def history(zone: str = None, hours: int = 1) -> list:
        """Return crowd readings for the last N hours, optionally filtered by zone."""
        since = datetime.utcnow() - timedelta(hours=hours)
        q = CrowdData.query.filter(CrowdData.timestamp >= since)
        if zone:
            q = q.filter(CrowdData.zone == zone)
        q = q.order_by(CrowdData.timestamp.asc())
        return [r.to_dict() for r in q.limit(2000).all()]

    @staticmethod
    def latest_per_zone() -> dict:
        """Return the latest count per zone from the DB (fallback if Redis unavailable)."""
        from sqlalchemy import func, text
        # Subquery: latest timestamp per zone
        sub = (
            db.session.query(
                CrowdData.zone,
                func.max(CrowdData.timestamp).label("max_ts")
            )
            .group_by(CrowdData.zone)
            .subquery()
        )
        rows = (
            db.session.query(CrowdData)
            .join(sub, (CrowdData.zone == sub.c.zone) & (CrowdData.timestamp == sub.c.max_ts))
            .all()
        )
        return {r.zone: r.count for r in rows}
