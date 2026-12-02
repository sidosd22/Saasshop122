"""
Invoice Repository
"""
from datetime import date
from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload
from frigo_gestion_pro.app.models.invoice import Invoice, InvoiceItem
from frigo_gestion_pro.app.repositories.base_repository import BaseRepository


class InvoiceRepository(BaseRepository[Invoice]):
    def __init__(self):
        super().__init__(Invoice)

    def get_by_number(self, session: Session, invoice_number: str) -> Optional[Invoice]:
        stmt = (
            select(Invoice)
            .where(Invoice.invoice_number == invoice_number)
            .options(
                selectinload(Invoice.customer),
                selectinload(Invoice.items),
                selectinload(Invoice.payments),
            )
        )
        return session.execute(stmt).scalar_one_or_none()

    def get_by_customer(self, session: Session, customer_id: int) -> List[Invoice]:
        stmt = (
            select(Invoice)
            .where(Invoice.customer_id == customer_id)
            .options(selectinload(Invoice.items), selectinload(Invoice.payments))
            .order_by(Invoice.issue_date.desc())
        )
        return list(session.execute(stmt).scalars().all())

    def get_by_status(self, session: Session, status: str) -> List[Invoice]:
        stmt = (
            select(Invoice)
            .where(Invoice.status == status)
            .options(selectinload(Invoice.customer))
            .order_by(Invoice.issue_date.desc())
        )
        return list(session.execute(stmt).scalars().all())

    def get_by_date_range(self, session: Session, start_date: date, end_date: date) -> List[Invoice]:
        stmt = (
            select(Invoice)
            .where(Invoice.issue_date.between(start_date, end_date))
            .options(selectinload(Invoice.customer), selectinload(Invoice.items))
            .order_by(Invoice.issue_date.desc())
        )
        return list(session.execute(stmt).scalars().all())
