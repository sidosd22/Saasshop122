"""
Product Catalog Service
"""
from typing import Any, Dict, List, Optional
from frigo_gestion_pro.app.database.connection import DatabaseManager
from frigo_gestion_pro.app.models.audit import AuditLog
from frigo_gestion_pro.app.models.product import Product
from frigo_gestion_pro.app.repositories.audit_repository import AuditRepository
from frigo_gestion_pro.app.repositories.product_repository import ProductRepository
from frigo_gestion_pro.app.security.permissions import Permissions, require_permission
from frigo_gestion_pro.app.security.validator import (
    ValidationError,
    validate_percentage,
    validate_positive_number,
    validate_required_string,
)
from frigo_gestion_pro.app.utils.logger import logger


class ProductService:
    """Manages agricultural and frozen product directory, tariffs, and freinte loss defaults."""

    def __init__(self, db_manager: Optional[DatabaseManager] = None):
        self.db = db_manager or DatabaseManager()
        self.product_repo = ProductRepository()
        self.audit_repo = AuditRepository()

    def get_all_products(self, active_only: bool = False) -> List[Product]:
        with self.db.session_scope() as session:
            products = self.product_repo.get_active(session) if active_only else self.product_repo.get_all(session)
            for p in products:
                session.expunge(p)
            return products

    def get_product_by_id(self, product_id: int) -> Optional[Product]:
        with self.db.session_scope() as session:
            p = self.product_repo.get_by_id(session, product_id)
            if p:
                session.expunge(p)
            return p

    @require_permission(Permissions.PRODUCTS_CREATE)
    def create_product(
        self,
        name: str,
        code: Optional[str] = None,
        category: str = "GÉNÉRAL",
        default_freinte_percentage: float = 2.0,
        default_unit_price: float = 0.0,
        default_pricing_unit: str = "PER_KG_DAY",
        ideal_temp_c: float = 2.0,
        humidity_percentage: float = 85.0,
        notes: Optional[str] = None,
        operator_username: str = "SYSTEM",
    ) -> Product:
        name_clean = validate_required_string(name, "name", min_len=2)
        freinte = validate_percentage(default_freinte_percentage, "default_freinte_percentage")
        price = validate_positive_number(default_unit_price, "default_unit_price", allow_zero=True)

        with self.db.session_scope() as session:
            product = Product(
                name=name_clean,
                category=category.strip().upper(),
                default_freinte_percentage=freinte,
                default_unit_price=price,
                default_pricing_unit=default_pricing_unit,
                ideal_temp_c=float(ideal_temp_c),
                humidity_percentage=float(humidity_percentage),
                notes=notes.strip() if notes else None,
                active=True,
            )
            self.product_repo.add(session, product)

            audit = AuditLog(
                username=operator_username,
                action="CREATE_PRODUCT",
                entity="PRODUCT",
                entity_id=str(product.id),
                details=f"Product '{product.name}' created.",
            )
            self.audit_repo.add(session, audit)
            session.expunge(product)
            logger.info(f"Product '{product.name}' created.")
            return product

    @require_permission(Permissions.PRODUCTS_EDIT)
    def update_product(
        self,
        product_id: int,
        name: str,
        category: str,
        default_freinte_percentage: float,
        default_unit_price: float,
        default_pricing_unit: str,
        ideal_temp_c: float,
        humidity_percentage: float,
        notes: Optional[str] = None,
        active: bool = True,
        operator_username: str = "SYSTEM",
    ) -> Product:
        name_clean = validate_required_string(name, "name", min_len=2)
        freinte = validate_percentage(default_freinte_percentage, "default_freinte_percentage")
        price = validate_positive_number(default_unit_price, "default_unit_price", allow_zero=True)

        with self.db.session_scope() as session:
            product = self.product_repo.get_by_id(session, product_id)
            if not product:
                raise ValidationError("product", "Product not found.")

            product.name = name_clean
            product.category = category.strip().upper()
            product.default_freinte_percentage = freinte
            product.default_unit_price = price
            product.default_pricing_unit = default_pricing_unit
            product.ideal_temp_c = float(ideal_temp_c)
            product.humidity_percentage = float(humidity_percentage)
            product.notes = notes.strip() if notes else None
            product.active = active

            audit = AuditLog(
                username=operator_username,
                action="UPDATE_PRODUCT",
                entity="PRODUCT",
                entity_id=str(product.id),
                details=f"Product '{product.name}' updated.",
            )
            self.audit_repo.add(session, audit)
            session.expunge(product)
            return product

    @require_permission(Permissions.PRODUCTS_DELETE)
    def delete_product(self, product_id: int, operator_username: str = "SYSTEM") -> bool:
        with self.db.session_scope() as session:
            product = self.product_repo.get_by_id(session, product_id)
            if not product:
                return False

            if len(product.storage_batches) > 0:
                # Soft delete
                product.active = False
                audit = AuditLog(
                    username=operator_username,
                    action="DEACTIVATE_PRODUCT",
                    entity="PRODUCT",
                    entity_id=str(product_id),
                    details=f"Product ID {product_id} deactivated (in use).",
                )
            else:
                self.product_repo.delete(session, product)
                audit = AuditLog(
                    username=operator_username,
                    action="DELETE_PRODUCT",
                    entity="PRODUCT",
                    entity_id=str(product_id),
                    details=f"Product ID {product_id} permanently deleted.",
                )
            self.audit_repo.add(session, audit)
            return True
