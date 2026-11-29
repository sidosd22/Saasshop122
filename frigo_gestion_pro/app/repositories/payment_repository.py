"""
Payment Repository
"""
from datetime import date
from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload
from frigo_gestion_pro.app.models.payment import Payment
from frigo_gestion_pro.app.repositories.base_repository import BaseRepository


class PaymentRepository(BaseRepository[Payment]):
    def __init__(self):
        super().__init__(Payment)

    def get_by_customer(self, session: Session, customer_id: int) -> List[Payment]:
        stmt = (
            select(Payment)
            .where(Payment.customer_id == customer_id)
            .options(selectinload(Payment.invoice))
            .order_by(Payment.payment_date.desc())
        )
        return list(session.execute(stmt).scalars().all())

    def get_by_invoice(self, session: Session, invoice_id: int) -> List[Payment]:
        stmt = (
            select(Payment)
            .where(Payment.invoice_id == invoice_id)
            .order_by(Payment.payment_date.desc())
        )
        return list(session.execute(stmt).scalars().all())

    def get_by_date_range(self, session: Session, start_date: date, end_date: date) -> List[Payment]:
        stmt = (
            select(Payment)
            .where(Payment.payment_date.between(start_date, end_date))
            .options(selectinload(Payment.customer), selectinload(Payment.invoice))
            .order_by(Payment.payment_date.desc())
        )
        return list(session.execute(stmt).scalars().all())
