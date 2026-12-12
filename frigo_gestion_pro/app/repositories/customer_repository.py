"""
Customer Repository
"""
from typing import List, Optional
from sqlalchemy import or_, select
from sqlalchemy.orm import Session
from frigo_gestion_pro.app.models.customer import Customer
from frigo_gestion_pro.app.repositories.base_repository import BaseRepository


class CustomerRepository(BaseRepository[Customer]):
    def __init__(self):
        super().__init__(Customer)

    def search(self, session: Session, query: str, limit: int = 50) -> List[Customer]:
        q = f"%{query.strip()}%"
        stmt = (
            select(Customer)
            .where(
                or_(
                    Customer.name.ilike(q),
                    Customer.phone.ilike(q),
                    Customer.company.ilike(q),
                    Customer.tax_identifier.ilike(q),
                )
            )
            .order_by(Customer.name)
            .limit(limit)
        )
        return list(session.execute(stmt).scalars().all())

    def get_all_ordered(self, session: Session) -> List[Customer]:
        stmt = select(Customer).order_by(Customer.name)
        return list(session.execute(stmt).scalars().all())
