"""
User and Role Repository
"""
from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload
from frigo_gestion_pro.app.models.user import Permission, Role, User
from frigo_gestion_pro.app.repositories.base_repository import BaseRepository


class UserRepository(BaseRepository[User]):
    def __init__(self):
        super().__init__(User)

    def get_by_username(self, session: Session, username: str) -> Optional[User]:
        stmt = (
            select(User)
            .where(User.username == username)
            .options(selectinload(User.roles).selectinload(Role.permissions))
        )
        return session.execute(stmt).scalar_one_or_none()

    def get_all_with_roles(self, session: Session) -> List[User]:
        stmt = select(User).options(selectinload(User.roles).selectinload(Role.permissions)).order_by(User.full_name)
        return list(session.execute(stmt).scalars().all())

    def get_role_by_code(self, session: Session, code: str) -> Optional[Role]:
        stmt = select(Role).where(Role.code == code).options(selectinload(Role.permissions))
        return session.execute(stmt).scalar_one_or_none()

    def get_all_roles(self, session: Session) -> List[Role]:
        stmt = select(Role).options(selectinload(Role.permissions)).order_by(Role.name_fr)
        return list(session.execute(stmt).scalars().all())

    def get_all_permissions(self, session: Session) -> List[Permission]:
        stmt = select(Permission).order_by(Permission.category, Permission.code)
        return list(session.execute(stmt).scalars().all())
