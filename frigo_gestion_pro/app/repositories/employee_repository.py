"""
Employee Repository
"""
from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.orm import Session
from frigo_gestion_pro.app.models.employee import Employee
from frigo_gestion_pro.app.repositories.base_repository import BaseRepository


class EmployeeRepository(BaseRepository[Employee]):
    def __init__(self):
        super().__init__(Employee)

    def get_all_ordered(self, session: Session) -> List[Employee]:
        stmt = select(Employee).order_by(Employee.last_name.asc(), Employee.first_name.asc())
        return list(session.execute(stmt).scalars().all())

    def get_active(self, session: Session) -> List[Employee]:
        stmt = (
            select(Employee)
            .where(Employee.is_active == True)
            .order_by(Employee.last_name.asc(), Employee.first_name.asc())
        )
        return list(session.execute(stmt).scalars().all())

    def search(self, session: Session, query: str) -> List[Employee]:
        pattern = f"%{query}%"
        stmt = (
            select(Employee)
            .where(
                (Employee.first_name.ilike(pattern))
                | (Employee.last_name.ilike(pattern))
                | (Employee.position.ilike(pattern))
                | (Employee.phone.ilike(pattern))
            )
            .order_by(Employee.last_name.asc())
        )
        return list(session.execute(stmt).scalars().all())
