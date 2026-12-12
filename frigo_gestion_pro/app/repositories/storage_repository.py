"""
Storage Batch Repository
"""
from datetime import date
from typing import List, Optional
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload
from frigo_gestion_pro.app.models.storage import BatchStatus, StorageBatch, StorageItem
from frigo_gestion_pro.app.repositories.base_repository import BaseRepository


class StorageRepository(BaseRepository[StorageBatch]):
    def __init__(self):
        super().__init__(StorageBatch)

    def get_by_batch_number(self, session: Session, batch_number: str) -> Optional[StorageBatch]:
        stmt = (
            select(StorageBatch)
            .where(StorageBatch.batch_number == batch_number)
            .options(
                selectinload(StorageBatch.customer),
                selectinload(StorageBatch.product),
                selectinload(StorageBatch.chamber),
                selectinload(StorageBatch.storage_items),
            )
        )
        return session.execute(stmt).scalar_one_or_none()

    def get_active_batches(self, session: Session) -> List[StorageBatch]:
        stmt = (
            select(StorageBatch)
            .where(StorageBatch.status.in_([BatchStatus.ACTIVE.value, BatchStatus.PARTIALLY_EXITED.value, "ACTIVE", "PARTIALLY_EXITED", "STORED"]))
            .options(
                selectinload(StorageBatch.customer),
                selectinload(StorageBatch.product),
                selectinload(StorageBatch.chamber),
            )
            .order_by(StorageBatch.entry_date.desc())
        )
        return list(session.execute(stmt).scalars().all())

    def get_batches_by_customer(self, session: Session, customer_id: int) -> List[StorageBatch]:
        stmt = (
            select(StorageBatch)
            .where(StorageBatch.customer_id == customer_id)
            .options(
                selectinload(StorageBatch.product),
                selectinload(StorageBatch.chamber),
            )
            .order_by(StorageBatch.entry_date.desc())
        )
        return list(session.execute(stmt).scalars().all())

    def get_batches_by_chamber(self, session: Session, chamber_id: int) -> List[StorageBatch]:
        stmt = (
            select(StorageBatch)
            .where(
                StorageBatch.chamber_id == chamber_id,
                StorageBatch.status.in_([BatchStatus.ACTIVE.value, BatchStatus.PARTIALLY_EXITED.value, "ACTIVE", "PARTIALLY_EXITED", "STORED"]),
            )
            .options(
                selectinload(StorageBatch.customer),
                selectinload(StorageBatch.product),
            )
        )
        return list(session.execute(stmt).scalars().all())

    def get_batches_entered_on(self, session: Session, target_date: date) -> List[StorageBatch]:
        stmt = (
            select(StorageBatch)
            .where(StorageBatch.entry_date == target_date)
            .options(
                selectinload(StorageBatch.customer),
                selectinload(StorageBatch.product),
                selectinload(StorageBatch.chamber),
            )
        )
        return list(session.execute(stmt).scalars().all())
