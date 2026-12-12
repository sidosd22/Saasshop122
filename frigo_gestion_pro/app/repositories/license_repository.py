"""
License Repository
"""
from typing import Optional
from sqlalchemy import select
from sqlalchemy.orm import Session
from frigo_gestion_pro.app.models.license import LicenseRecord
from frigo_gestion_pro.app.repositories.base_repository import BaseRepository


class LicenseRepository(BaseRepository[LicenseRecord]):
    def __init__(self):
        super().__init__(LicenseRecord)

    def get_latest_license(self, session: Session) -> Optional[LicenseRecord]:
        stmt = select(LicenseRecord).order_by(LicenseRecord.id.desc()).limit(1)
        return session.execute(stmt).scalar_one_or_none()
