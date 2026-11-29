from datetime import date
from decimal import Decimal

import pytest

from frigo_gestion_pro.app.business.invoice_generator import SequenceGenerator
from frigo_gestion_pro.app.business.occupancy_calculator import OccupancyCalculator
from frigo_gestion_pro.app.database.connection import DatabaseManager
from frigo_gestion_pro.app.models.chamber import Chamber
from frigo_gestion_pro.app.models.customer import Customer
from frigo_gestion_pro.app.models.invoice import Invoice, InvoiceStatus
from frigo_gestion_pro.app.models.payment import Payment
from frigo_gestion_pro.app.models.product import Product
from frigo_gestion_pro.app.security import session as auth_session
from frigo_gestion_pro.app.security.validator import ValidationError
from frigo_gestion_pro.app.services.invoice_service import InvoiceService
from frigo_gestion_pro.app.services.report_service import ReportService
from frigo_gestion_pro.app.services.storage_service import StorageService


@pytest.fixture
def owner_context():
    owner = type(
        "Owner",
        (),
        {"username": "qa-owner", "is_owner": True, "has_permission": lambda self, permission: True},
    )()
    auth_session.set_current_user(owner)
    try:
        yield
    finally:
        auth_session.clear_current_user()


def _seed_inventory(db, *, box_capacity=100):
    with db.session_scope() as session:
        customer = Customer(name="Customer QA")
        chamber = Chamber(name="Chamber QA", code="QA-01", capacity_kg=5000, capacity_boxes=box_capacity)
        product = Product(
            name="Frozen QA Product",
            category="Food",
            default_storage_price=Decimal("10.00"),
            default_unit_price=Decimal("10.00"),
        )
        session.add_all([customer, chamber, product])
        session.flush()
        return customer.id, chamber.id, product.id


def test_fixed_batch_is_charged_once_and_exit_pallets_are_saved(tmp_path, owner_context):
    db = DatabaseManager(f"sqlite:///{tmp_path / 'fixed.db'}")
    db.create_all_tables()
    try:
        customer_id, chamber_id, product_id = _seed_inventory(db)
        storage = StorageService(db)
        entry = storage.create_entry_shipment(
            customer_id,
            [{
                "product_id": product_id,
                "chamber_id": chamber_id,
                "weight_kg": 1000,
                "box_count": 10,
                "pallet_count": 4,
                "unit_price": 100,
                "pricing_unit": "FIXED_BATCH",
                "freinte_percentage": 0,
            }],
        )
        batch_id = entry.items[0].batch_id

        first = storage.create_exit_shipment(
            customer_id, [{"batch_id": batch_id, "weight_kg": 500, "box_count": 5, "pallet_count": 2}]
        )
        second = storage.create_exit_shipment(
            customer_id, [{"batch_id": batch_id, "weight_kg": 500, "box_count": 5, "pallet_count": 2}]
        )

        assert first.calculated_fee == Decimal("100.00")
        assert second.calculated_fee == Decimal("0.00")
        assert first.total_pallet_count == second.total_pallet_count == 2
        assert first.items[0].pallet_count == second.items[0].pallet_count == 2
        closed_batch = storage.get_batch_by_id(batch_id)
        assert closed_batch.actual_exit_date == date.today()
        assert closed_batch.status == "EXITED"
    finally:
        db.close()


def test_last_weight_exit_cannot_leave_tracked_boxes_uncloseable(tmp_path, owner_context):
    db = DatabaseManager(f"sqlite:///{tmp_path / 'stuck-batch.db'}")
    db.create_all_tables()
    try:
        customer_id, chamber_id, product_id = _seed_inventory(db)
        storage = StorageService(db)
        entry = storage.create_entry_shipment(
            customer_id,
            [{"product_id": product_id, "chamber_id": chamber_id, "weight_kg": 100, "box_count": 10}],
        )
        batch_id = entry.items[0].batch_id
        with pytest.raises(ValidationError, match="All remaining tracked boxes"):
            storage.create_exit_shipment(customer_id, [{"batch_id": batch_id, "weight_kg": 100, "box_count": 0}])
        batch = storage.get_batch_by_id(batch_id)
        assert batch.remaining_weight_kg == Decimal("100.00")
        assert batch.remaining_box_count == 10
        assert batch.status == "ACTIVE"
    finally:
        db.close()


def test_zero_box_capacity_means_untracked_and_box_full_status_is_respected(tmp_path, owner_context):
    db = DatabaseManager(f"sqlite:///{tmp_path / 'box-capacity.db'}")
    db.create_all_tables()
    try:
        customer_id, chamber_id, product_id = _seed_inventory(db, box_capacity=0)
        StorageService(db).create_entry_shipment(
            customer_id,
            [{"product_id": product_id, "chamber_id": chamber_id, "weight_kg": 50, "box_count": 5}],
        )

        metrics = OccupancyCalculator.calculate_chamber_occupancy(
            {"id": 1, "name": "Test", "code": "T", "capacity_kg": 1000, "capacity_boxes": 10, "status": "AVAILABLE"},
            [{"chamber_id": 1, "status": "ACTIVE", "remaining_weight_kg": 500, "remaining_box_count": 10}],
        )
        assert metrics.calculated_status == "FULL"
    finally:
        db.close()


def test_exit_shipment_invoice_generation_is_idempotent(tmp_path, owner_context):
    db = DatabaseManager(f"sqlite:///{tmp_path / 'invoice-once.db'}")
    db.create_all_tables()
    try:
        customer_id, chamber_id, product_id = _seed_inventory(db)
        storage = StorageService(db)
        entry = storage.create_entry_shipment(
            customer_id,
            [{"product_id": product_id, "chamber_id": chamber_id, "weight_kg": 100, "box_count": 2, "unit_price": 5}],
        )
        exit_doc = storage.create_exit_shipment(
            customer_id,
            [{"batch_id": entry.items[0].batch_id, "weight_kg": 100, "box_count": 2}],
        )
        invoices = InvoiceService(db)
        first = invoices.create_invoice_from_exit_shipment(exit_doc.id)
        again = invoices.create_invoice_from_exit_shipment(exit_doc.id)

        assert first.id == again.id
        assert first.source_shipment_id == exit_doc.id
        assert len(invoices.get_all_invoices()) == 1
    finally:
        db.close()


def test_financial_summary_supports_open_ended_date_ranges(tmp_path, owner_context):
    db = DatabaseManager(f"sqlite:///{tmp_path / 'date-ranges.db'}")
    db.create_all_tables()
    try:
        with db.session_scope() as session:
            customer = Customer(name="Date Range Customer")
            session.add(customer)
            session.flush()
            for year, amount in ((2024, "100.00"), (2026, "200.00")):
                session.add(
                    Invoice(
                        invoice_number=f"QA-{year}-000001",
                        customer_id=customer.id,
                        issue_date=date(year, 1, 1),
                        subtotal=Decimal(amount),
                        tax_rate=Decimal("0.00"),
                        tax_amount=Decimal("0.00"),
                        total_amount=Decimal(amount),
                        paid_amount=Decimal("0.00"),
                        remaining_balance=Decimal(amount),
                        status=InvoiceStatus.UNPAID.value,
                    )
                )

        reports = ReportService(db)
        from_start = reports.get_financial_summary(start_date=date(2025, 1, 1))
        through_end = reports.get_financial_summary(end_date=date(2025, 12, 31))
        assert from_start.total_invoiced_revenue == Decimal("200.00")
        assert through_end.total_invoiced_revenue == Decimal("100.00")
    finally:
        db.close()


def test_period_receipt_for_older_invoice_does_not_make_receivables_negative(tmp_path, owner_context):
    db = DatabaseManager(f"sqlite:///{tmp_path / 'as-of-receivables.db'}")
    db.create_all_tables()
    try:
        with db.session_scope() as session:
            customer = Customer(name="Receivables Customer")
            session.add(customer)
            session.flush()
            invoice = Invoice(
                invoice_number="QA-OLD-000001",
                customer_id=customer.id,
                issue_date=date(2024, 1, 1),
                subtotal=Decimal("100.00"),
                tax_rate=Decimal("0.00"),
                tax_amount=Decimal("0.00"),
                total_amount=Decimal("100.00"),
                paid_amount=Decimal("40.00"),
                remaining_balance=Decimal("60.00"),
                status=InvoiceStatus.PARTIALLY_PAID.value,
            )
            session.add(invoice)
            session.flush()
            session.add(
                Payment(
                    payment_number="QA-PAY-000001",
                    customer_id=customer.id,
                    invoice_id=invoice.id,
                    amount=Decimal("40.00"),
                    payment_method="CASH",
                    payment_date=date(2026, 3, 15),
                )
            )

        summary = ReportService(db).get_financial_summary(
            start_date=date(2026, 3, 1), end_date=date(2026, 3, 31)
        )
        assert summary.total_invoiced_revenue == Decimal("0.00")
        assert summary.total_collected_payments == Decimal("40.00")
        assert summary.total_outstanding_receivables == Decimal("60.00")
    finally:
        db.close()


def test_slash_terminated_invoice_prefix_increments_from_existing_sequence(tmp_path):
    db = DatabaseManager(f"sqlite:///{tmp_path / 'prefix.db'}")
    db.create_all_tables()
    try:
        with db.session_scope() as session:
            customer = Customer(name="Prefix Customer")
            session.add(customer)
            session.flush()
            session.add(
                Invoice(
                    invoice_number="INV/2026/000001",
                    customer_id=customer.id,
                    issue_date=date(2026, 1, 1),
                    subtotal=Decimal("0.00"),
                    tax_rate=Decimal("0.00"),
                    tax_amount=Decimal("0.00"),
                    total_amount=Decimal("0.00"),
                    paid_amount=Decimal("0.00"),
                    remaining_balance=Decimal("0.00"),
                    status=InvoiceStatus.UNPAID.value,
                )
            )
            session.flush()
            assert SequenceGenerator.generate_invoice_number(
                session, year=2026, prefix_template="INV/2026/"
            ) == "INV/2026/000002"
    finally:
        db.close()
