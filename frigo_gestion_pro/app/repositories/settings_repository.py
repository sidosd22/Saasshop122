"""
Settings Repository
"""
from typing import Dict, Optional
from sqlalchemy import select
from sqlalchemy.orm import Session
from frigo_gestion_pro.app.models.setting import Setting
from frigo_gestion_pro.app.repositories.base_repository import BaseRepository


class SettingsRepository(BaseRepository[Setting]):
    def __init__(self):
        super().__init__(Setting)

    def get_value(self, session: Session, key: str, default: Optional[str] = None) -> Optional[str]:
        stmt = select(Setting.value).where(Setting.key == key)
        val = session.execute(stmt).scalar_one_or_none()
        return val if val is not None else default

    def set_value(self, session: Session, key: str, value: str, category: str = "GENERAL", description: Optional[str] = None) -> Setting:
        stmt = select(Setting).where(Setting.key == key)
        setting = session.execute(stmt).scalar_one_or_none()
        if setting:
            setting.value = str(value)
            if description:
                setting.description = description
        else:
            setting = Setting(key=key, value=str(value), category=category, description=description)
            session.add(setting)
        session.flush()
        return setting

    def get_all_as_dict(self, session: Session) -> Dict[str, str]:
        stmt = select(Setting)
        settings = session.execute(stmt).scalars().all()
        return {s.key: s.value for s in settings}
