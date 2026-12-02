"""
License Service: Coordinates cryptographic manager with database audit logs
"""
import base64
import json
from typing import Optional
from frigo_gestion_pro.app.database.connection import DatabaseManager
from frigo_gestion_pro.app.database.base import utcnow_naive
from frigo_gestion_pro.app.licensing.manager import LicenseManager
from frigo_gestion_pro.app.licensing.validator import LicenseInfo
from frigo_gestion_pro.app.models.audit import AuditLog
from frigo_gestion_pro.app.models.license import LicenseRecord
from frigo_gestion_pro.app.repositories.audit_repository import AuditRepository
from frigo_gestion_pro.app.repositories.license_repository import LicenseRepository
from frigo_gestion_pro.app.security.hardware import get_machine_id
from frigo_gestion_pro.app.security.permissions import Permissions, require_permission
from frigo_gestion_pro.app.utils.logger import logger


class LicenseService:
    """Provides high-level licensing status and activation operations."""

    def __init__(self, db_manager: Optional[DatabaseManager] = None):
        self.db = db_manager or DatabaseManager()
        self.manager = LicenseManager()
        self.license_repo = LicenseRepository()
        self.audit_repo = AuditRepository()

    def get_machine_id(self) -> str:
        return get_machine_id()

    def get_current_license(self) -> Optional[LicenseInfo]:
        return self.manager.get_current_license()

    def verify_active_license(self):
        """Return a stable (is_valid, metadata) pair for UI consumers."""
        info = self.manager.get_current_license()
        if info is None:
            return False, {}
        metadata = {
            "license_id": info.license_id,
            "customer_name": info.customer_name,
            "company_name": info.company_name,
            "license_type": info.edition,
            "edition": info.edition,
            "machine_id": info.machine_id,
            "features": list(info.features or []),
            "max_chambers": info.max_chambers,
            "expires_at": info.expires_at.isoformat() if info.expires_at else None,
        }
        return bool(info.is_valid), metadata

    def is_license_active(self) -> bool:
        return self.manager.is_license_valid()

    @require_permission(Permissions.LICENSE_ACTIVATE)
    def activate_license(self, license_text: str, operator_username: str = "SYSTEM") -> LicenseInfo:
        """Activates a new cryptographic license key."""
        info = self.manager.activate_license(license_text)
        raw_text = license_text.strip()
        decoded = raw_text
        if not decoded.startswith("{"):
            decoded = base64.b64decode(decoded.encode("utf-8")).decode("utf-8")
        bundle = json.loads(decoded)
        payload = bundle.get("payload")
        signature = bundle.get("signature")
        if not isinstance(payload, dict) or not isinstance(signature, str):
            raise ValueError("Activated license payload is incomplete.")
        raw_payload = json.dumps(payload, ensure_ascii=False, sort_keys=True)
        features = payload.get("features", info.features or [])
        features_json = json.dumps(features, ensure_ascii=False)

        with self.db.session_scope() as session:
            record = LicenseRecord(
                license_id=info.license_id,
                customer_name=info.customer_name,
                company_name=info.company_name,
                edition=info.edition,
                machine_id=info.machine_id,
                issued_at=info.issued_at,
                expires_at=info.expires_at,
                features=features_json,
                max_chambers=info.max_chambers,
                signature=signature,
                raw_payload=raw_payload,
                status="ACTIVE",
                activated_at=utcnow_naive(),
                last_verified_at=utcnow_naive(),
            )
            self.license_repo.add(session, record)

            audit = AuditLog(
                username=operator_username,
                action="ACTIVATE_LICENSE",
                entity="LICENSE",
                entity_id=info.license_id,
                details=f"License #{info.license_id} ({info.edition}) activated for {info.company_name}",
            )
            self.audit_repo.add(session, audit)

        return info
