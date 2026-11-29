"""
Temperature and Humidity Monitoring Service
"""
from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional
from frigo_gestion_pro.app.database.connection import DatabaseManager
from frigo_gestion_pro.app.database.base import utcnow_naive
from frigo_gestion_pro.app.models.audit import AuditLog
from frigo_gestion_pro.app.models.chamber import Chamber
from frigo_gestion_pro.app.models.temperature import TemperatureLog
from frigo_gestion_pro.app.repositories.audit_repository import AuditRepository
from frigo_gestion_pro.app.repositories.chamber_repository import ChamberRepository
from frigo_gestion_pro.app.repositories.temperature_repository import TemperatureRepository
from frigo_gestion_pro.app.security.permissions import Permissions, require_permission
from frigo_gestion_pro.app.security.validator import ValidationError
from frigo_gestion_pro.app.utils.logger import logger


class TemperatureService:
    """Handles cold chain temperature logging, threshold checks, and historical logs."""

    def __init__(self, db_manager: Optional[DatabaseManager] = None):
        self.db = db_manager or DatabaseManager()
        self.temp_repo = TemperatureRepository()
        self.chamber_repo = ChamberRepository()
        self.audit_repo = AuditRepository()

    def get_recent_logs(self, limit: int = 100) -> List[TemperatureLog]:
        with self.db.session_scope() as session:
            logs = self.temp_repo.get_all_ordered(session, limit=limit)
            for lg in logs:
                _ = lg.chamber.code
                session.expunge(lg)
            return logs

    def get_chamber_logs(self, chamber_id: int, limit: int = 50) -> List[TemperatureLog]:
        with self.db.session_scope() as session:
            logs = self.temp_repo.get_recent_by_chamber(session, chamber_id, limit=limit)
            for lg in logs:
                _ = lg.chamber.code
                session.expunge(lg)
            return logs

    @require_permission(Permissions.TEMPERATURE_RECORD)
    def record_temperature(
        self,
        chamber_id: int,
        temperature_c: float,
        humidity_percentage: Optional[float] = None,
        timestamp: Optional[datetime] = None,
        notes: Optional[str] = None,
        operator_username: str = "SYSTEM",
    ) -> TemperatureLog:
        """Records a temperature probe measurement."""
        rec_time = timestamp or utcnow_naive()

        with self.db.session_scope() as session:
            chamber = self.chamber_repo.get_by_id(session, chamber_id)
            if not chamber:
                raise ValidationError("chamber", "Chamber not found.")

            temp_val = Decimal(str(temperature_c))
            hum_val = Decimal(str(humidity_percentage)) if humidity_percentage is not None else None

            log_entry = TemperatureLog(
                chamber_id=chamber.id,
                temperature=temp_val,
                humidity=hum_val,
                timestamp=rec_time,
                recorded_by=operator_username,
                notes=notes.strip() if notes else None,
            )
            self.temp_repo.add(session, log_entry)

            # Check if out of bounds and log warning
            if temp_val < chamber.temperature_min or temp_val > chamber.temperature_max:
                audit = AuditLog(
                    username=operator_username,
                    action="TEMP_ALERT",
                    entity="CHAMBER",
                    entity_id=chamber.code,
                    details=f"ALERT: Chamber {chamber.code} temp {temp_val}°C outside nominal [{chamber.temperature_min}°C - {chamber.temperature_max}°C]",
                )
                self.audit_repo.add(session, audit)
                logger.warning(f"Temperature alert in chamber {chamber.code}: {temp_val}°C")

            _ = log_entry.chamber.code
            session.expunge(log_entry)
            return log_entry
