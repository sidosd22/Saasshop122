"""
Cold Chamber Management Service
"""
from typing import Any, Dict, List, Optional
from frigo_gestion_pro.app.business.occupancy import OccupancyCalculator
from frigo_gestion_pro.app.database.connection import DatabaseManager
from frigo_gestion_pro.app.models.audit import AuditLog
from frigo_gestion_pro.app.models.chamber import Chamber, ChamberStatus
from frigo_gestion_pro.app.repositories.audit_repository import AuditRepository
from frigo_gestion_pro.app.repositories.chamber_repository import ChamberRepository
from frigo_gestion_pro.app.security.permissions import Permissions, require_permission
from frigo_gestion_pro.app.security.validator import (
    ValidationError,
    validate_positive_number,
    validate_required_string,
)
from frigo_gestion_pro.app.utils.logger import logger


class ChamberService:
    """Handles cold chamber configuration, capacity, status, and live occupancy calculation."""

    def __init__(self, db_manager: Optional[DatabaseManager] = None):
        self.db = db_manager or DatabaseManager()
        self.chamber_repo = ChamberRepository()
        self.audit_repo = AuditRepository()

    def get_all_chambers(self) -> List[Chamber]:
        with self.db.session_scope() as session:
            chambers = self.chamber_repo.get_all_ordered(session)
            for c in chambers:
                for b in c.storage_batches:
                    _ = b.batch_number, b.status, b.remaining_weight_kg
                session.expunge(c)
            return chambers

    def get_chamber_by_id(self, chamber_id: int) -> Optional[Chamber]:
        with self.db.session_scope() as session:
            c = self.chamber_repo.get_with_batches(session, chamber_id)
            if not c:
                c = self.chamber_repo.get_by_id(session, chamber_id)
            if c:
                for b in c.storage_batches:
                    _ = b.batch_number, b.status, b.remaining_weight_kg
                session.expunge(c)
            return c

    def get_chamber_occupancy_report(self) -> List[Dict[str, Any]]:
        """Calculates live occupancy rates and status for all chambers."""
        with self.db.session_scope() as session:
            chambers = self.chamber_repo.get_all_ordered(session)
            report = []
            for c in chambers:
                c_dict = c.to_dict()
                # Aggregate active batches
                active_batches = [
                    b.to_dict() for b in c.storage_batches
                    if str(b.status).upper() in ("ACTIVE", "PARTIALLY_EXITED", "STORED")
                ]
                metrics = OccupancyCalculator.compute_chamber_occupancy(c_dict, active_batches)
                metrics_dict = metrics.to_dict()
                # Normalize aliases expected by the table view and preserve chamber temperature data.
                metrics_dict.update({
                    "id": c.id,
                    "code": c.code,
                    "name": c.name,
                    "temp_min_c": float(c.temperature_min),
                    "temp_max_c": float(c.temperature_max),
                })
                report.append(metrics_dict)
            return report

    @require_permission(Permissions.CHAMBERS_CREATE)
    def create_chamber(
        self,
        code: str,
        name: str,
        capacity_kg: Optional[float] = None,
        capacity_tonnes: Optional[float] = None,
        capacity_boxes: int = 0,
        temp_min_c: float = 0.0,
        temp_max_c: float = 4.0,
        notes: Optional[str] = None,
        operator_username: str = "SYSTEM",
    ) -> Chamber:
        code_clean = validate_required_string(code, "code", min_len=1, max_len=20).upper()
        name_clean = validate_required_string(name, "name", min_len=2)
        if capacity_kg is None and capacity_tonnes is not None:
            cap_kg = float(capacity_tonnes) * 1000.0
        else:
            cap_kg = validate_positive_number(capacity_kg or 10000.0, "capacity_kg")

        with self.db.session_scope() as session:
            existing = self.chamber_repo.get_by_code(session, code_clean)
            if existing:
                raise ValidationError("code", f"Chamber code '{code_clean}' already exists.")

            chamber = Chamber(
                code=code_clean,
                name=name_clean,
                capacity_kg=cap_kg,
                capacity_boxes=int(capacity_boxes) if capacity_boxes else 0,
                temperature_min=float(temp_min_c),
                temperature_max=float(temp_max_c),
                status=ChamberStatus.AVAILABLE.value,
                notes=notes.strip() if notes else None,
            )
            self.chamber_repo.add(session, chamber)

            audit = AuditLog(
                username=operator_username,
                action="CREATE_CHAMBER",
                entity="CHAMBER",
                entity_id=str(chamber.id),
                details=f"Chamber '{chamber.code}' ({chamber.capacity_kg} kg) created.",
            )
            self.audit_repo.add(session, audit)
            session.expunge(chamber)
            logger.info(f"Chamber '{chamber.code}' created.")
            return chamber

    @require_permission(Permissions.CHAMBERS_EDIT)
    def update_chamber(
        self,
        chamber_id: int,
        name: str,
        capacity_kg: float,
        capacity_boxes: int = 0,
        temp_min_c: float = 0.0,
        temp_max_c: float = 4.0,
        status: Optional[str] = None,
        notes: Optional[str] = None,
        operator_username: str = "SYSTEM",
    ) -> Chamber:
        name_clean = validate_required_string(name, "name", min_len=2)
        cap_kg = validate_positive_number(capacity_kg, "capacity_kg")

        with self.db.session_scope() as session:
            chamber = self.chamber_repo.get_by_id(session, chamber_id)
            if not chamber:
                raise ValidationError("chamber", "Chamber not found.")

            chamber.name = name_clean
            chamber.capacity_kg = cap_kg
            chamber.capacity_boxes = int(capacity_boxes)
            chamber.temp_min_c = float(temp_min_c)
            chamber.temp_max_c = float(temp_max_c)
            if status:
                chamber.status = status
            chamber.notes = notes.strip() if notes else None

            audit = AuditLog(
                username=operator_username,
                action="UPDATE_CHAMBER",
                entity="CHAMBER",
                entity_id=str(chamber.id),
                details=f"Chamber '{chamber.code}' updated.",
            )
            self.audit_repo.add(session, audit)
            session.expunge(chamber)
            return chamber

    @require_permission(Permissions.CHAMBERS_DELETE)
    def delete_chamber(self, chamber_id: int, operator_username: str = "SYSTEM") -> bool:
        with self.db.session_scope() as session:
            chamber = self.chamber_repo.get_by_id(session, chamber_id)
            if not chamber:
                return False

            if len(chamber.storage_batches) > 0:
                raise ValidationError("chamber", "Cannot delete chamber containing historical or active storage batches.")
            # Temperature logs are cold-chain evidence and are cascade-deleted with
            # the chamber. Keep the chamber (deactivate it) while any log exists.
            from sqlalchemy import select
            from frigo_gestion_pro.app.models.temperature import TemperatureLog
            has_logs = session.execute(
                select(TemperatureLog.id).where(TemperatureLog.chamber_id == chamber.id).limit(1)
            ).first() is not None
            if has_logs:
                raise ValidationError(
                    "chamber",
                    "This chamber has temperature history (HACCP records) and cannot be deleted. Set it to maintenance instead.",
                )

            self.chamber_repo.delete(session, chamber)
            audit = AuditLog(
                username=operator_username,
                action="DELETE_CHAMBER",
                entity="CHAMBER",
                entity_id=str(chamber_id),
                details=f"Chamber ID {chamber_id} deleted.",
            )
            self.audit_repo.add(session, audit)
            return True
