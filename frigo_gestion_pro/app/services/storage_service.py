"""
Cold Storage Operations Service
Handles deposits (Bon d'Entrée), withdrawals (Bon de Sortie), batch tracking, and freinte/billing calculations.
"""
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional
from frigo_gestion_pro.app.business.freinte import FreinteCalculator
from frigo_gestion_pro.app.business.pricing import PricingCalculator
from frigo_gestion_pro.app.business.sequence import SequenceGenerator
from frigo_gestion_pro.app.database.connection import DatabaseManager
from frigo_gestion_pro.app.models.audit import AuditLog
from frigo_gestion_pro.app.models.chamber import Chamber, ChamberStatus
from frigo_gestion_pro.app.models.customer import Customer
from frigo_gestion_pro.app.models.product import Product
from frigo_gestion_pro.app.models.shipment import Shipment, ShipmentItem, ShipmentType
from frigo_gestion_pro.app.models.storage import BatchStatus, StorageBatch, StorageItem
from frigo_gestion_pro.app.repositories.audit_repository import AuditRepository
from frigo_gestion_pro.app.repositories.chamber_repository import ChamberRepository
from frigo_gestion_pro.app.repositories.customer_repository import CustomerRepository
from frigo_gestion_pro.app.repositories.product_repository import ProductRepository
from frigo_gestion_pro.app.repositories.shipment_repository import ShipmentRepository
from frigo_gestion_pro.app.repositories.settings_repository import SettingsRepository
from frigo_gestion_pro.app.repositories.storage_repository import StorageRepository
from frigo_gestion_pro.app.security.permissions import Permissions, require_permission
from frigo_gestion_pro.app.security.validator import (
    ValidationError,
    validate_positive_number,
    validate_percentage,
)
from frigo_gestion_pro.app.utils.logger import logger


class StorageService:
    """Core domain service for cold storage movements and stock lifecycle."""

    def __init__(self, db_manager: Optional[DatabaseManager] = None):
        self.db = db_manager or DatabaseManager()
        self.storage_repo = StorageRepository()
        self.shipment_repo = ShipmentRepository()
        self.customer_repo = CustomerRepository()
        self.chamber_repo = ChamberRepository()
        self.product_repo = ProductRepository()
        self.audit_repo = AuditRepository()
        self.settings_repo = SettingsRepository()

    def get_active_batches(self) -> List[StorageBatch]:
        """Returns all batches currently in cold storage."""
        with self.db.session_scope() as session:
            batches = self.storage_repo.get_active_batches(session)
            for b in batches:
                # Eager load relationships before expunging
                _ = b.customer.name, b.product.name, b.chamber.code
                session.expunge(b)
            return batches

    def get_batch_by_id(self, batch_id: int) -> Optional[StorageBatch]:
        with self.db.session_scope() as session:
            batch = self.storage_repo.get_by_id(session, batch_id)
            if batch:
                _ = batch.customer.name, batch.product.name, batch.chamber.code
                session.expunge(batch)
            return batch

    def get_batch_by_number(self, batch_number: str) -> Optional[StorageBatch]:
        with self.db.session_scope() as session:
            batch = self.storage_repo.get_by_batch_number(session, batch_number)
            if batch:
                _ = batch.customer.name, batch.product.name, batch.chamber.code
                session.expunge(batch)
            return batch

    def get_all_shipments(self, shipment_type: Optional[str] = None) -> List[Shipment]:
        with self.db.session_scope() as session:
            shipments = self.shipment_repo.get_by_type_and_date(session, shipment_type=shipment_type)
            for s in shipments:
                _ = s.customer.name
                for item in s.items:
                    _ = item.product.name if item.product else None
                session.expunge(s)
            return shipments

    def get_shipment_by_number(self, shipment_number: str) -> Optional[Shipment]:
        with self.db.session_scope() as session:
            shipment = self.shipment_repo.get_by_number(session, shipment_number)
            if shipment:
                _ = shipment.customer.name
                for it in shipment.items:
                    _ = it.product.name if it.product else None
                session.expunge(shipment)
            return shipment

    @require_permission(Permissions.STORAGE_ENTRY)
    def create_entry_shipment(
        self,
        customer_id: int,
        items_data: List[Dict[str, Any]],
        shipment_date: Optional[date] = None,
        driver_name: Optional[str] = None,
        vehicle_plate: Optional[str] = None,
        notes: Optional[str] = None,
        operator_username: str = "SYSTEM",
    ) -> Shipment:
        """
        Processes a storage deposit (Bon d'Entrée).
        Creates shipment, batches, and assigns lots to chambers.
        """
        if not items_data:
            raise ValidationError("items", "At least one item is required for entry.")

        op_date = shipment_date or date.today()

        with self.db.session_scope() as session:
            customer = self.customer_repo.get_by_id(session, customer_id)
            if not customer:
                raise ValidationError("customer", "Customer not found.")

            # Generate unique Bon d'Entrée number
            be_number = SequenceGenerator.generate_bon_entree_number(session)
            shipment = Shipment(
                shipment_number=be_number,
                shipment_type=ShipmentType.ENTRY.value,
                customer_id=customer.id,
                shipment_date=op_date,
                driver_name=driver_name.strip() if driver_name else None,
                vehicle_plate=vehicle_plate.strip().upper() if vehicle_plate else None,
                notes=notes.strip() if notes else None,
                created_by=operator_username,
            )

            total_weight = Decimal("0.0")
            total_boxes = 0
            total_pallets = 0

            for idx, it in enumerate(items_data):
                product_id = int(it["product_id"])
                chamber_id = int(it["chamber_id"])
                weight = Decimal(str(validate_positive_number(it["weight_kg"], f"items[{idx}].weight_kg")))
                box_count = int(it.get("box_count", 0))
                pallet_count = int(it.get("pallet_count", 0))
                if box_count < 0:
                    raise ValidationError(f"items[{idx}].box_count", "Cannot be negative.")
                if pallet_count < 0:
                    raise ValidationError(f"items[{idx}].pallet_count", "Cannot be negative.")
                pricing_unit = str(it.get("pricing_unit", "PER_KG_DAY"))
                freinte_pct = Decimal(str(validate_percentage(it.get("freinte_percentage", 2.0), f"items[{idx}].freinte_percentage")))
                unit_price = Decimal(str(validate_positive_number(it.get("unit_price", 0.0), f"items[{idx}].unit_price", allow_zero=True)))
                if pricing_unit == "PER_PALLET_MONTH" and pallet_count <= 0:
                    raise ValidationError(f"items[{idx}].pallet_count", "Pallet count is required for per-pallet pricing.")

                product = self.product_repo.get_by_id(session, product_id)
                chamber = self.chamber_repo.get_by_id(session, chamber_id)
                if not product or not chamber:
                    raise ValidationError("item", "Invalid product or chamber specified.")
                if chamber.status == ChamberStatus.MAINTENANCE.value:
                    raise ValidationError("chamber_id", f"Chamber {chamber.code} is under maintenance and cannot receive stock.")

                # Enforce physical chamber capacity before creating the lot.
                # Include all active/partial lots already present plus earlier
                # items from this same transaction targeting the chamber.
                existing_batches = self.storage_repo.get_batches_by_chamber(session, chamber.id)
                occupied_weight = sum((Decimal(str(b.remaining_weight_kg or 0)) for b in existing_batches), Decimal("0.00"))
                occupied_boxes = sum((int(b.remaining_box_count or 0) for b in existing_batches), 0)
                if occupied_weight + weight > Decimal(str(chamber.capacity_kg)):
                    raise ValidationError(
                        "weight_kg",
                        f"Chamber {chamber.code} capacity exceeded: {occupied_weight + weight} kg > {chamber.capacity_kg} kg.",
                    )
                # A zero box limit means box tracking is disabled for this
                # chamber; positive limits are enforced as hard capacity.
                if chamber.capacity_boxes > 0 and occupied_boxes + box_count > chamber.capacity_boxes:
                    raise ValidationError(
                        "box_count",
                        f"Chamber {chamber.code} box capacity exceeded: {occupied_boxes + box_count} > {chamber.capacity_boxes}.",
                    )

                # Generate Batch Lot Number
                batch_number = SequenceGenerator.generate_batch_number(session, product.name, idx + 1)

                batch = StorageBatch(
                    batch_number=batch_number,
                    customer_id=customer.id,
                    product_id=product.id,
                    chamber_id=chamber.id,
                    entry_date=op_date,
                    initial_weight_kg=weight,
                    initial_box_count=box_count,
                    initial_pallet_count=pallet_count,
                    remaining_weight_kg=weight,
                    remaining_box_count=box_count,
                    remaining_pallet_count=pallet_count,
                    freinte_percentage=freinte_pct,
                    unit_price=unit_price,
                    pricing_unit=pricing_unit,
                    status=BatchStatus.ACTIVE.value,
                    notes=it.get("notes"),
                )
                session.add(batch)
                session.flush()

                # Add individual storage item row
                storage_item = StorageItem(
                    batch_id=batch.id,
                    box_count=box_count,
                    weight_kg=weight,
                )
                session.add(storage_item)

                # Link to Shipment item
                shipment_item = ShipmentItem(
                    batch_id=batch.id,
                    product_id=product.id,
                    chamber_id=chamber.id,
                    box_count=box_count,
                    pallet_count=pallet_count,
                    weight_kg=weight,
                    freinte_percentage=freinte_pct,
                    unit_price=unit_price,
                    pricing_unit=pricing_unit,
                )
                shipment.items.append(shipment_item)

                total_weight += weight
                total_boxes += box_count
                total_pallets += pallet_count

            shipment.total_weight_kg = total_weight
            shipment.total_box_count = total_boxes
            shipment.total_pallet_count = total_pallets
            self.shipment_repo.add(session, shipment)

            audit = AuditLog(
                username=operator_username,
                action="CREATE_ENTRY_SHIPMENT",
                entity="SHIPMENT",
                entity_id=shipment.shipment_number,
                details=f"Bon d'Entrée #{shipment.shipment_number} ({total_weight} kg, {total_boxes} boxes) for {customer.name}",
            )
            self.audit_repo.add(session, audit)
            
            # Eager load relationships before expunging
            _ = shipment.customer.name
            for itm in shipment.items:
                _ = itm.product.name, itm.chamber.code, itm.batch.batch_number
            session.expunge(shipment)
            logger.info(f"Entry shipment '{shipment.shipment_number}' created successfully.")
            return shipment

    @require_permission(Permissions.STORAGE_EXIT)
    def create_exit_shipment(
        self,
        customer_id: int,
        exit_items_data: List[Dict[str, Any]],
        shipment_date: Optional[date] = None,
        driver_name: Optional[str] = None,
        vehicle_plate: Optional[str] = None,
        notes: Optional[str] = None,
        operator_username: str = "SYSTEM",
    ) -> Shipment:
        """
        Processes a stock exit (Bon de Sortie).
        Calculates storage duration, applies freinte loss, computes storage fees,
        and decrements batch stock.
        """
        if not exit_items_data:
            raise ValidationError("items", "At least one item is required for exit.")

        exit_dt = shipment_date or date.today()

        with self.db.session_scope() as session:
            customer = self.customer_repo.get_by_id(session, customer_id)
            if not customer:
                raise ValidationError("customer", "Customer not found.")

            bs_number = SequenceGenerator.generate_bon_sortie_number(session)
            shipment = Shipment(
                shipment_number=bs_number,
                shipment_type=ShipmentType.EXIT.value,
                customer_id=customer.id,
                shipment_date=exit_dt,
                driver_name=driver_name.strip() if driver_name else None,
                vehicle_plate=vehicle_plate.strip().upper() if vehicle_plate else None,
                notes=notes.strip() if notes else None,
                created_by=operator_username,
            )

            total_weight = Decimal("0.0")
            total_freinte = Decimal("0.0")
            total_net_weight = Decimal("0.0")
            total_boxes = 0
            total_pallets = 0
            total_fee = Decimal("0.0")
            max_duration = 0

            for idx, it in enumerate(exit_items_data):
                batch_id = int(it["batch_id"])
                exit_weight = Decimal(str(validate_positive_number(it["weight_kg"], f"items[{idx}].weight_kg")))
                exit_boxes = int(it.get("box_count", 0))
                exit_pallets = int(it.get("pallet_count", 0))
                if exit_boxes < 0:
                    raise ValidationError(f"items[{idx}].box_count", "Cannot be negative.")
                if exit_pallets < 0:
                    raise ValidationError(f"items[{idx}].pallet_count", "Cannot be negative.")

                batch = self.storage_repo.get_by_id(session, batch_id)
                if not batch:
                    raise ValidationError("batch", f"Batch with ID {batch_id} not found.")
                if batch.customer_id != customer.id:
                    raise ValidationError(
                        "batch",
                        f"Lot {batch.batch_number} belongs to another customer and cannot be released under customer {customer.name}.",
                    )
                if batch.status == BatchStatus.EXITED.value:
                    raise ValidationError("batch", f"Lot {batch.batch_number} is already fully exited.")

                if exit_weight > batch.remaining_weight_kg:
                    raise ValidationError(
                        "weight_kg",
                        f"Exit weight ({exit_weight} kg) exceeds remaining batch weight ({batch.remaining_weight_kg} kg) for Lot {batch.batch_number}.",
                    )

                if exit_boxes > batch.remaining_box_count:
                    raise ValidationError(
                        "box_count",
                        f"Exit box count ({exit_boxes}) exceeds remaining boxes ({batch.remaining_box_count}) for Lot {batch.batch_number}.",
                    )

                if exit_pallets > batch.remaining_pallet_count:
                    raise ValidationError(
                        "pallet_count",
                        f"Exit pallet count ({exit_pallets}) exceeds remaining pallets ({batch.remaining_pallet_count}) for Lot {batch.batch_number}.",
                    )
                # Prevent a batch from becoming impossible to close: once all
                # weight is removed, any tracked boxes/pallets must leave too.
                if batch.remaining_weight_kg - exit_weight <= Decimal("0.001"):
                    if batch.initial_box_count > 0 and exit_boxes < batch.remaining_box_count:
                        raise ValidationError(
                            "box_count",
                            "All remaining tracked boxes must be included when exiting all remaining weight.",
                        )
                    if batch.initial_pallet_count > 0 and exit_pallets < batch.remaining_pallet_count:
                        raise ValidationError(
                            "pallet_count",
                            "All remaining tracked pallets must be included when exiting all remaining weight.",
                        )
                if batch.pricing_unit == "PER_PALLET_MONTH" and exit_pallets <= 0:
                    raise ValidationError("pallet_count", "Pallet count is required for per-pallet pricing.")

                # Calculate duration in storage. Never silently accept an exit before entry.
                if exit_dt < batch.entry_date:
                    raise ValidationError(
                        "shipment_date",
                        f"Exit date ({exit_dt.isoformat()}) cannot be before entry date ({batch.entry_date.isoformat()}) for Lot {batch.batch_number}."
                    )
                duration_days = max(1, (exit_dt - batch.entry_date).days)
                if duration_days > max_duration:
                    max_duration = duration_days

                # Freinte calculation
                freinte_pct = batch.freinte_percentage
                freinte_kg, net_weight_kg = FreinteCalculator.compute_net_and_freinte(exit_weight, freinte_pct)

                # FIXED/FIXED_BATCH is a one-time charge per batch, not per
                # withdrawal. The first withdrawal carries the charge; later
                # partial withdrawals carry a zero-price line.
                charge_unit_price = batch.unit_price
                if batch.pricing_unit in ("FIXED", "FIXED_BATCH") and batch.status in (
                    BatchStatus.PARTIALLY_EXITED.value,
                    BatchStatus.PARTIALLY_RELEASED.value,
                ):
                    charge_unit_price = Decimal("0.00")

                # Storage fee calculation (billable on net weight after freinte)
                item_fee = PricingCalculator.calculate_storage_fee(
                    pricing_unit=batch.pricing_unit,
                    unit_price=charge_unit_price,
                    weight_kg=net_weight_kg,
                    box_count=exit_boxes,
                    pallet_count=exit_pallets,
                    entry_date=batch.entry_date,
                    exit_date=exit_dt,
                )

                # Update batch remaining amounts
                batch.remaining_weight_kg -= exit_weight
                batch.remaining_box_count -= exit_boxes
                batch.remaining_pallet_count -= exit_pallets
                weight_depleted = batch.remaining_weight_kg <= Decimal("0.001")
                boxes_depleted = batch.remaining_box_count <= 0
                pallets_depleted = batch.remaining_pallet_count <= 0
                box_tracking_enabled = batch.initial_box_count > 0
                pallet_tracking_enabled = batch.initial_pallet_count > 0
                if weight_depleted and (not box_tracking_enabled or boxes_depleted) and (not pallet_tracking_enabled or pallets_depleted):
                    batch.remaining_weight_kg = Decimal("0.0")
                    if not box_tracking_enabled:
                        batch.remaining_box_count = 0
                    if not pallet_tracking_enabled:
                        batch.remaining_pallet_count = 0
                    batch.status = BatchStatus.EXITED.value
                    batch.actual_exit_date = exit_dt
                else:
                    batch.status = BatchStatus.PARTIALLY_EXITED.value

                # Create Shipment Item
                shipment_item = ShipmentItem(
                    batch_id=batch.id,
                    product_id=batch.product_id,
                    chamber_id=batch.chamber_id,
                    box_count=exit_boxes,
                    pallet_count=exit_pallets,
                    weight_kg=exit_weight,
                    freinte_percentage=freinte_pct,
                    freinte_weight_kg=freinte_kg,
                    net_weight_kg=net_weight_kg,
                    unit_price=charge_unit_price,
                    pricing_unit=batch.pricing_unit,
                    duration_days=duration_days,
                    line_total=item_fee,
                )
                shipment.items.append(shipment_item)

                total_weight += exit_weight
                total_freinte += freinte_kg
                total_net_weight += net_weight_kg
                total_boxes += exit_boxes
                total_pallets += exit_pallets
                total_fee += item_fee

            shipment.total_weight_kg = total_weight
            shipment.total_box_count = total_boxes
            shipment.total_pallet_count = total_pallets
            shipment.freinte_kg = total_freinte
            shipment.net_weight_kg = total_net_weight
            shipment.calculated_fee = total_fee
            shipment.duration_days = max_duration

            self.shipment_repo.add(session, shipment)

            currency_code = self.settings_repo.get_value(session, "currency_code", "DZD") or "DZD"
            audit = AuditLog(
                username=operator_username,
                action="CREATE_EXIT_SHIPMENT",
                entity="SHIPMENT",
                entity_id=shipment.shipment_number,
                details=f"Bon de Sortie #{shipment.shipment_number} ({total_weight} kg out, fee: {total_fee} {currency_code})",
            )
            self.audit_repo.add(session, audit)

            _ = shipment.customer.name
            for itm in shipment.items:
                _ = itm.product.name, itm.chamber.code, itm.batch.batch_number
            session.expunge(shipment)
            logger.info(f"Exit shipment '{shipment.shipment_number}' created successfully.")
            return shipment
