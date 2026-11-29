"""
Backup Record Repository
"""
from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload
from frigo_gestion_pro.app.models.backup import BackupRecord
from frigo_gestion_pro.app.repositories.base_repository import BaseRepository


class BackupRepository(BaseRepository[BackupRecord]):
    def __init__(self):
        super().__init__(BackupRecord)

    def get_recent(self, session: Session, limit: int = 50) -> List[BackupRecord]:
        stmt = select(BackupRecord).options(selectinload(BackupRecord.user)).order_by(BackupRecord.created_at.desc()).limit(limit)
        return list(session.execute(stmt).scalars().all())

    def get_by_checksum(self, session: Session, checksum: str) -> Optional[BackupRecord]:
        stmt = select(BackupRecord).where(BackupRecord.checksum_sha256 == checksum)
        return session.execute(stmt).scalar_one_or_none()
