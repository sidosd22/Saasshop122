"""
Shipment Repository (Bons d'Entrée et Bons de Sortie)
"""
from datetime import date
from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload
from frigo_gestion_pro.app.models.shipment import Shipment, ShipmentItem, ShipmentType
from frigo_gestion_pro.app.repositories.base_repository import BaseRepository


class ShipmentRepository(BaseRepository[Shipment]):
    def __init__(self):
        super().__init__(Shipment)

    def get_by_number(self, session: Session, shipment_number: str) -> Optional[Shipment]:
        stmt = (
            select(Shipment)
            .where(Shipment.shipment_number == shipment_number)
            .options(
                selectinload(Shipment.customer),
                selectinload(Shipment.items).selectinload(ShipmentItem.product),
                selectinload(Shipment.items).selectinload(ShipmentItem.chamber),
                selectinload(Shipment.items).selectinload(ShipmentItem.batch),
            )
        )
        return session.execute(stmt).scalar_one_or_none()

    def get_by_type_and_date(
        self, session: Session, shipment_type: Optional[str] = None, target_date: Optional[date] = None
    ) -> List[Shipment]:
        stmt = select(Shipment).options(
            selectinload(Shipment.customer),
            selectinload(Shipment.items).selectinload(ShipmentItem.product),
            selectinload(Shipment.items).selectinload(ShipmentItem.chamber),
            selectinload(Shipment.items).selectinload(ShipmentItem.batch),
        )
        if shipment_type:
            stmt = stmt.where(Shipment.shipment_type == shipment_type)
        if target_date:
            stmt = stmt.where(Shipment.shipment_date == target_date)

        stmt = stmt.order_by(Shipment.shipment_date.desc(), Shipment.id.desc())
        return list(session.execute(stmt).scalars().all())

    def get_by_customer(self, session: Session, customer_id: int) -> List[Shipment]:
        stmt = (
            select(Shipment)
            .where(Shipment.customer_id == customer_id)
            .options(
                selectinload(Shipment.items).selectinload(ShipmentItem.product),
                selectinload(Shipment.items).selectinload(ShipmentItem.chamber),
                selectinload(Shipment.items).selectinload(ShipmentItem.batch),
            )
            .order_by(Shipment.shipment_date.desc())
        )
        return list(session.execute(stmt).scalars().all())
