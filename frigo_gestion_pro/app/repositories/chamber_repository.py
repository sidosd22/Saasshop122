"""
Cold Chamber Repository
"""
from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload
from frigo_gestion_pro.app.models.chamber import Chamber
from frigo_gestion_pro.app.repositories.base_repository import BaseRepository


class ChamberRepository(BaseRepository[Chamber]):
    def __init__(self):
        super().__init__(Chamber)

    def get_by_code(self, session: Session, code: str) -> Optional[Chamber]:
        stmt = select(Chamber).where(Chamber.code == code)
        return session.execute(stmt).scalar_one_or_none()

    def get_all_ordered(self, session: Session) -> List[Chamber]:
        stmt = select(Chamber).order_by(Chamber.code)
        return list(session.execute(stmt).scalars().all())

    def get_with_batches(self, session: Session, chamber_id: int) -> Optional[Chamber]:
        stmt = select(Chamber).where(Chamber.id == chamber_id).options(selectinload(Chamber.storage_batches))
        return session.execute(stmt).scalar_one_or_none()
