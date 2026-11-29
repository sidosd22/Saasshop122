"""
Base Generic Repository Implementation
"""
from typing import Any, Generic, List, Optional, Type, TypeVar
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from frigo_gestion_pro.app.database.base import Base

T = TypeVar("T", bound=Base)


class BaseRepository(Generic[T]):
    """Generic repository providing standardized CRUD operations."""

    def __init__(self, model_class: Type[T]):
        self.model_class = model_class

    def get_by_id(self, session: Session, entity_id: int) -> Optional[T]:
        return session.get(self.model_class, entity_id)

    def get_all(self, session: Session, limit: Optional[int] = None, offset: Optional[int] = None) -> List[T]:
        stmt = select(self.model_class)
        if offset is not None:
            stmt = stmt.offset(offset)
        if limit is not None:
            stmt = stmt.limit(limit)
        return list(session.execute(stmt).scalars().all())

    def count(self, session: Session) -> int:
        stmt = select(func.count()).select_from(self.model_class)
        return session.execute(stmt).scalar() or 0

    def add(self, session: Session, entity: T) -> T:
        session.add(entity)
        session.flush()
        return entity

    def delete(self, session: Session, entity: T) -> None:
        session.delete(entity)
        session.flush()
