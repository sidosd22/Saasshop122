"""
Temperature Log Repository
"""
from datetime import datetime
from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.orm import Session
from frigo_gestion_pro.app.models.temperature import TemperatureLog
from frigo_gestion_pro.app.repositories.base_repository import BaseRepository


class TemperatureRepository(BaseRepository[TemperatureLog]):
    def __init__(self):
        super().__init__(TemperatureLog)

    def get_recent_by_chamber(self, session: Session, chamber_id: int, limit: int = 20) -> List[TemperatureLog]:
        stmt = (
            select(TemperatureLog)
            .where(TemperatureLog.chamber_id == chamber_id)
            .order_by(TemperatureLog.timestamp.desc())
            .limit(limit)
        )
        return list(session.execute(stmt).scalars().all())

    def get_by_date_range(self, session: Session, chamber_id: int, start_time: datetime, end_time: datetime) -> List[TemperatureLog]:
        stmt = (
            select(TemperatureLog)
            .where(
                TemperatureLog.chamber_id == chamber_id,
                TemperatureLog.timestamp.between(start_time, end_time),
            )
            .order_by(TemperatureLog.timestamp.asc())
        )
        return list(session.execute(stmt).scalars().all())

    def get_all_ordered(self, session: Session, limit: int = 100) -> List[TemperatureLog]:
        stmt = select(TemperatureLog).order_by(TemperatureLog.timestamp.desc()).limit(limit)
        return list(session.execute(stmt).scalars().all())
