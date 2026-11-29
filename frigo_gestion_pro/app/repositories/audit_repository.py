"""
Audit Log Repository
"""
from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.orm import Session
from frigo_gestion_pro.app.models.audit import AuditLog
from frigo_gestion_pro.app.repositories.base_repository import BaseRepository


class AuditRepository(BaseRepository[AuditLog]):
    def __init__(self):
        super().__init__(AuditLog)

    def get_recent(self, session: Session, limit: int = 100, offset: int = 0) -> List[AuditLog]:
        stmt = select(AuditLog).order_by(AuditLog.timestamp.desc()).offset(offset).limit(limit)
        return list(session.execute(stmt).scalars().all())

    def get_by_entity(self, session: Session, entity: str, entity_id: Optional[str] = None) -> List[AuditLog]:
        stmt = select(AuditLog).where(AuditLog.entity == entity)
        if entity_id:
            stmt = stmt.where(AuditLog.entity_id == entity_id)
        stmt = stmt.order_by(AuditLog.timestamp.desc())
        return list(session.execute(stmt).scalars().all())
