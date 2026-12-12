from decimal import Decimal
from pathlib import Path

import pytest

from frigo_gestion_pro.app.business.accounting_engine import AccountingEngine
from frigo_gestion_pro.app.config.countries import CountryRegistry
from frigo_gestion_pro.app.database.connection import DatabaseManager
from frigo_gestion_pro.app.security import session as auth_session
from frigo_gestion_pro.app.reports.excel_exporter import ExcelExporter
from frigo_gestion_pro.app.services.settings_service import SettingsService
from frigo_gestion_pro.app.utils.helpers import currency_label, format_currency


@pytest.fixture(autouse=True)
def _owner_session():
    """Country/settings changes are permission-gated; run these tests as the OWNER."""
    owner = type(
        "Owner",
        (),
        {"username": "release-owner", "id": 1, "is_superuser": True, "has_permission": lambda self, permission: True},
    )()
    auth_session.set_current_user(owner)
    try:
        yield
    finally:
        auth_session.clear_current_user()


def test_country_registry_has_multiple_regions_and_custom_country():
    codes = set(CountryRegistry.get_country_codes())
    assert {"DZ", "MA", "SN", "EG", "SA", "AE", "LY"}.issubset(codes)
    assert CountryRegistry.get_country("SA").currency_code == "SAR"
    assert CountryRegistry.get_country("MA").currency_code == "MAD"


def test_country_switch_persists_currency_tax_and_prefix(tmp_path):
    db = DatabaseManager(f"sqlite:///{tmp_path / 'global.db'}")
    db.create_all_tables()
    service = SettingsService(db)
    service.set_country("SA", apply_presets=True)
    assert service.get_currency_code() == "SAR"
    assert service.get_tax_rate() == 15.0
    assert "FACT-SA-" in service.get_invoice_prefix_format()
    service.set_country("MA", apply_presets=True)
    assert service.get_currency_code() == "MAD"
    assert service.get_tax_rate() == 20.0
    assert format_currency(Decimal("12500.50")).endswith("DH")
    db.close()


def test_currency_context_is_not_stuck_on_dzd(tmp_path):
    db = DatabaseManager(f"sqlite:///{tmp_path / 'currency.db'}")
    db.create_all_tables()
    service = SettingsService(db)
    service.set_country("AE", apply_presets=True)
    assert service.get_currency_code() == "AED"
    assert "AED" in currency_label()
    assert "DZD" not in format_currency(Decimal("1000"))
    db.close()


def test_accounting_is_tax_aware_and_deposit_safe():
    invoices = [{"id": 1, "status": "UNPAID", "subtotal": Decimal("100"), "tax_amount": Decimal("20"), "total_amount": Decimal("120")}]
    payments = [{"id": 1, "invoice_id": 1, "amount": Decimal("60")}, {"id": 2, "invoice_id": None, "amount": Decimal("40")}]
    summary = AccountingEngine.calculate_summary(invoices, payments, [{"amount": Decimal("10")}], [{"amount": Decimal("5")}])
    assert summary.total_invoiced_revenue == Decimal("120.00")
    assert summary.total_tax_collected == Decimal("20.00")
    assert summary.total_tax_invoiced == Decimal("20.00")
    assert summary.total_outstanding_receivables == Decimal("20.00")
    assert summary.net_sales_revenue == Decimal("100.00")
    assert summary.cash_sales_revenue == Decimal("50.00")
    assert summary.unallocated_customer_deposits == Decimal("40.00")
    assert summary.net_profit_accrual == Decimal("85.00")
    assert summary.net_profit_cash_basis == Decimal("35.00")


def test_excel_headers_use_active_currency(tmp_path):
    out = tmp_path / "ledger.xlsx"
    ExcelExporter.export_financial_ledger([], str(out), currency="AED")
    import openpyxl
    wb = openpyxl.load_workbook(out, read_only=True)
    ws = wb.active
    assert ws["E1"].value == "Montant (AED)"
    wb.close()


def test_invoice_service_uses_active_country_tax_and_currency(tmp_path):
    from frigo_gestion_pro.app.models.customer import Customer
    from frigo_gestion_pro.app.services.invoice_service import InvoiceService
    from frigo_gestion_pro.app.security import session as auth_session
    db = DatabaseManager(f"sqlite:///{tmp_path / 'invoice.db'}")
    db.create_all_tables()
    owner = type("Owner", (), {"username": "owner", "is_owner": True, "has_permission": lambda self, p: True})()
    auth_session.set_current_user(owner)
    try:
        settings = SettingsService(db)
        settings.set_country("SA", apply_presets=True)
        with db.session_scope() as session:
            c = Customer(name="Saudi Client")
            session.add(c); session.flush(); cid = c.id
        inv = InvoiceService(db).create_invoice(cid, [{"description": "Cold storage", "quantity": 1, "unit_price": Decimal("1000")}])
        assert inv.invoice_number.startswith("FACT-SA-")
        assert inv.tax_rate == Decimal("15.00")
        assert inv.subtotal == Decimal("1000.00")
        assert inv.tax_amount == Decimal("150.00")
        assert inv.total_amount == Decimal("1150.00")
    finally:
        auth_session.clear_current_user(); db.close()


def test_custom_country_survives_restart(tmp_path):
    from frigo_gestion_pro.app.config.countries import CountryConfig
    db_path = tmp_path / "custom_country.db"
    db = DatabaseManager(f"sqlite:///{db_path}")
    db.create_all_tables()
    owner = type("Owner", (), {"username": "owner", "is_owner": True, "has_permission": lambda self, p: True})()
    from frigo_gestion_pro.app.security import session as auth_session
    auth_session.set_current_user(owner)
    try:
        service = SettingsService(db)
        cfg = CountryConfig(code="QA", name_fr="Qatar", name_ar="قطر", name_en="Qatar", currency_code="QAR", currency_symbol_fr="QAR", currency_symbol_ar="ر.ق", currency_symbol_en="QAR", tax_name="VAT", suggested_tax_rate=10.0, invoice_prefix_format="FACT-QA-{YEAR}-", is_custom=True)
        service.save_custom_country(cfg, operator_username="owner")
    finally:
        auth_session.clear_current_user(); db.close()
    db2 = DatabaseManager(f"sqlite:///{db_path}")
    db2.create_all_tables(); service2 = SettingsService(db2)
    assert CountryRegistry.get_country("QA").currency_code == "QAR"
    db2.close()
