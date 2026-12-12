from datetime import date, timedelta
from decimal import Decimal

import pytest

from frigo_gestion_pro.app.business.accounting_engine import AccountingEngine
from frigo_gestion_pro.app.business.pricing_calculator import PricingCalculator
from frigo_gestion_pro.app.business.freinte_calculator import FreinteCalculator
from frigo_gestion_pro.app.models.invoice import InvoiceStatus
from frigo_gestion_pro.app.reports.pdf_generator import PDFReportGenerator
from frigo_gestion_pro.app.security.permissions import PermissionDeniedError, Permissions
from frigo_gestion_pro.app.security import session as auth_session
from frigo_gestion_pro.app.services.report_service import ReportService


def test_pricing_models_are_deterministic():
    assert PricingCalculator.calculate_storage_fee(
        "PER_KG_DAY", Decimal("10.00"), date(2026, 1, 1), date(2026, 1, 4), Decimal("100")
    ) == Decimal("3000.00")
    assert PricingCalculator.calculate_storage_fee(
        "PER_KG_MONTH", Decimal("10.00"), date(2026, 1, 1), date(2026, 1, 30), Decimal("100")
    ) == Decimal("1000.00")
    assert PricingCalculator.calculate_storage_fee(
        "PER_KG_MONTH", Decimal("10.00"), date(2026, 1, 1), date(2026, 1, 31), Decimal("100")
    ) == Decimal("1000.00")
    assert PricingCalculator.calculate_storage_fee(
        "PER_PALLET_MONTH", Decimal("500.00"), date(2026, 1, 1), date(2026, 2, 1), pallet_count=2
    ) == Decimal("2000.00")
    assert PricingCalculator.calculate_storage_fee(
        "FIXED_BATCH", Decimal("1250.00"), date(2026, 1, 1), date(2026, 1, 20), weight_kg=1000
    ) == Decimal("1250.00")


def test_accounting_excludes_cancelled_and_uses_decimal():
    invoices = [
        {"status": InvoiceStatus.ISSUED.value, "total_amount": Decimal("119.99"), "tax_amount": Decimal("19.99")},
        {"status": InvoiceStatus.CANCELLED.value, "total_amount": Decimal("900.00"), "tax_amount": Decimal("100.00")},
    ]
    payments = [{"amount": Decimal("50.00")}, {"amount": Decimal("69.99")}]
    expenses = [{"amount": Decimal("10.01")}]
    salaries = [{"amount": Decimal("20.00")}]
    s = AccountingEngine.calculate_summary(invoices, payments, expenses, salaries)
    assert s.total_invoiced_revenue == Decimal("119.99")
    assert s.total_collected_payments == Decimal("119.99")
    assert s.total_outstanding_receivables == Decimal("0.00")
    assert s.net_profit == Decimal("69.99")


def test_reports_are_permission_gated():
    auth_session.clear_current_user()
    service = ReportService()
    with pytest.raises(PermissionDeniedError):
        service.get_kpi_dashboard_metrics()
    with pytest.raises(PermissionDeniedError):
        service.get_financial_summary()


def test_pdf_generation_including_arabic_and_currency(tmp_path):
    gen = PDFReportGenerator()
    company = {
        "company_name": "شركة فرِيجو ماناجر",
        "company_address": "الجزائر - سيدي بلعباس",
        "company_phone": "+213 550000000",
        "company_email": "test@example.com",
        "company_rc": "16/00-1234567B20",
        "company_nif": "002016123456789",
        "currency_code": "DZD",
    }
    invoice = {
        "invoice_number": "FACT-DZ-2026-00001",
        "issue_date": "30/09/2026",
        "due_date": "30/09/2026",
        "status": "ISSUED",
        "subtotal": Decimal("1000.00"),
        "tax_rate": Decimal("19.00"),
        "tax_amount": Decimal("190.00"),
        "total_amount": Decimal("1190.00"),
        "paid_amount": Decimal("500.00"),
        "remaining_balance": Decimal("690.00"),
        "customer": {"name": "زبون تجريبي", "company": "مؤسسة تجريبية", "address": "سيدي بلعباس", "tax_identifier": "NIF-123"},
        "items": [{"description": "تخزين لحم مجمد", "quantity": Decimal("100"), "unit_price": Decimal("10"), "total_price": Decimal("1000")}],
    }
    out = tmp_path / "invoice_ar.pdf"
    assert gen.generate_invoice_pdf(invoice, company, str(out)) == str(out)
    assert out.exists() and out.stat().st_size > 1000

    pay_out = tmp_path / "payment_ar.pdf"
    payment = {"payment_number": "REC-2026-00001", "payment_date": "30/09/2026", "amount": Decimal("500.00"), "payment_method": "ESPECES", "customer": {"name": "زبون تجريبي"}, "notes": "دفعة تجريبية"}
    assert gen.generate_payment_receipt_pdf(payment, company, str(pay_out)) == str(pay_out)
    assert pay_out.exists() and pay_out.stat().st_size > 1000


def test_storage_entry_and_exit_are_customer_safe_and_capacity_safe(tmp_path):
    from frigo_gestion_pro.app.database.connection import DatabaseManager
    from frigo_gestion_pro.app.models.customer import Customer
    from frigo_gestion_pro.app.models.chamber import Chamber
    from frigo_gestion_pro.app.models.product import Product
    from frigo_gestion_pro.app.services.storage_service import StorageService
    from frigo_gestion_pro.app.security import session as auth_session

    db = DatabaseManager(f"sqlite:///{tmp_path / 'e2e.db'}")
    db.create_all_tables()
    owner = type("Owner", (), {"username": "owner", "is_owner": True, "has_permission": lambda self, p: True})()
    auth_session.set_current_user(owner)
    try:
        with db.session_scope() as session:
            c1 = Customer(name="Client A")
            c2 = Customer(name="Client B")
            chamber = Chamber(name="Chambre 01", code="C01", capacity_kg=1000, capacity_boxes=100)
            product = Product(name="Viande", category="Viande", default_storage_price=Decimal("10"), default_unit_price=Decimal("10"))
            session.add_all([c1, c2, chamber, product])
            session.flush()
            ids = (c1.id, c2.id, chamber.id, product.id)

        service = StorageService(db)
        entry = service.create_entry_shipment(ids[0], [{
            "product_id": ids[3], "chamber_id": ids[2], "weight_kg": 900,
            "box_count": 90, "pallet_count": 0, "unit_price": 10,
            "pricing_unit": "PER_KG_DAY", "freinte_percentage": 2,
        }])
        batch_id = entry.items[0].batch_id

        with pytest.raises(Exception, match="capacity exceeded"):
            service.create_entry_shipment(ids[0], [{
                "product_id": ids[3], "chamber_id": ids[2], "weight_kg": 200,
                "box_count": 10, "pallet_count": 0, "unit_price": 10,
                "pricing_unit": "PER_KG_DAY", "freinte_percentage": 2,
            }])

        with pytest.raises(Exception, match="another customer"):
            service.create_exit_shipment(ids[1], [{"batch_id": batch_id, "weight_kg": 10, "box_count": 1}])

        exit_doc = service.create_exit_shipment(ids[0], [{"batch_id": batch_id, "weight_kg": 100, "box_count": 10}])
        assert Decimal(str(exit_doc.net_weight_kg)) == Decimal("98.00")
        assert Decimal(str(exit_doc.freinte_kg)) == Decimal("2.00")
        assert Decimal(str(exit_doc.calculated_fee)) == Decimal("980.00")
    finally:
        auth_session.clear_current_user()
        db.close()
