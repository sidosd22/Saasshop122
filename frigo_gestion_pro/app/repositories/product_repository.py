"""
Product Repository
"""
from typing import List, Optional
from sqlalchemy import or_, select
from sqlalchemy.orm import Session
from frigo_gestion_pro.app.models.product import Product
from frigo_gestion_pro.app.repositories.base_repository import BaseRepository


class ProductRepository(BaseRepository[Product]):
    def __init__(self):
        super().__init__(Product)

    def get_by_name(self, session: Session, name: str) -> Optional[Product]:
        stmt = select(Product).where(Product.name == name)
        return session.execute(stmt).scalar_one_or_none()

    def get_active(self, session: Session) -> List[Product]:
        stmt = select(Product).where(Product.active.is_(True)).order_by(Product.category, Product.name)
        return list(session.execute(stmt).scalars().all())

    def search(self, session: Session, query: str) -> List[Product]:
        q = f"%{query.strip()}%"
        stmt = (
            select(Product)
            .where(or_(Product.name.ilike(q), Product.category.ilike(q)))
            .order_by(Product.name)
        )
        return list(session.execute(stmt).scalars().all())
