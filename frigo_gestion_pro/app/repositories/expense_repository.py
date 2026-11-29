"""
Expense Repository
"""
from datetime import date
from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.orm import Session
from frigo_gestion_pro.app.models.expense import Expense
from frigo_gestion_pro.app.repositories.base_repository import BaseRepository


class ExpenseRepository(BaseRepository[Expense]):
    def __init__(self):
        super().__init__(Expense)

    def get_by_category(self, session: Session, category: str) -> List[Expense]:
        stmt = select(Expense).where(Expense.category == category).order_by(Expense.expense_date.desc())
        return list(session.execute(stmt).scalars().all())

    def get_by_date_range(self, session: Session, start_date: date, end_date: date) -> List[Expense]:
        stmt = (
            select(Expense)
            .where(Expense.expense_date.between(start_date, end_date))
            .order_by(Expense.expense_date.desc())
        )
        return list(session.execute(stmt).scalars().all())
