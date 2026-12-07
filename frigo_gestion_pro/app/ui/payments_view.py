"""
Payments and Cash Inflow Collections View
"""
import os
from datetime import date
from typing import Optional
from PySide6.QtCore import QDate, Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDateEdit,
    QDialog,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)
from frigo_gestion_pro.app.config.settings import APP_PATHS
from frigo_gestion_pro.app.i18n.translator import get_translator
from frigo_gestion_pro.app.models.payment import PaymentMethod
from frigo_gestion_pro.app.reports.pdf_generator import PDFReportGenerator
from frigo_gestion_pro.app.services.customer_service import CustomerService
from frigo_gestion_pro.app.services.invoice_service import InvoiceService
from frigo_gestion_pro.app.services.payment_service import PaymentService
from frigo_gestion_pro.app.services.settings_service import SettingsService
from frigo_gestion_pro.app.ui.widgets.header import PageHeader
from frigo_gestion_pro.app.utils.helpers import format_currency


class PaymentDialog(QDialog):
    """Wizard for recording customer payments and issuing official cash receipts."""

    def __init__(
        self,
        customer_service: CustomerService,
        invoice_service: InvoiceService,
        parent=None,
    ):
        super().__init__(parent)
        self.translator = get_translator()
        self.customer_service = customer_service
        self.invoice_service = invoice_service
        self.settings_service = SettingsService(self.invoice_service.db)

        self.setWindowTitle(self.translator.translate_text("Encaissement Règlement / تسجيل دفعة جديدة"))
        self.setFixedSize(440, 420)

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        form = QFormLayout()
        form.setSpacing(8)

        # Customer
        self.cb_customer = QComboBox()
        self.cb_customer.currentIndexChanged.connect(self._on_customer_changed)
        for c in self.customer_service.get_all_customers():
            self.cb_customer.addItem(c.name, c.id)
        form.addRow(self.translator.translate_text("Client *:"), self.cb_customer)

        # Invoice Link
        self.cb_invoice = QComboBox()
        self.cb_invoice.addItem(self.translator.translate_text("Non lié / Acompte libre"), None)
        form.addRow(self.translator.translate_text("Facture à Imputer:"), self.cb_invoice)

        # Amount
        self.sp_amount = QDoubleSpinBox()
        self.sp_amount.setRange(0.01, 100000000.0)
        self.sp_amount.setDecimals(2)
        self.sp_amount.setSuffix(f" {self.settings_service.get_currency_code()} ({self.settings_service.get_currency_symbol()})")
        self.sp_amount.setValue(10000.0)
        form.addRow(self.translator.translate_text("Montant Encaissé *:"), self.sp_amount)

        # Date
        self.dt_payment = QDateEdit()
        self.dt_payment.setCalendarPopup(True)
        self.dt_payment.setDate(QDate.currentDate())
        form.addRow(self.translator.translate_text("Date de Règlement:"), self.dt_payment)

        # Method
        self.cb_method = QComboBox()
        for m in PaymentMethod:
            self.cb_method.addItem(m.value, m.value)
        form.addRow(self.translator.translate_text("Mode de Règlement:"), self.cb_method)

        # Reference & Bank
        self.txt_ref = QLineEdit()
        self.txt_ref.setPlaceholderText(self.translator.translate_text("N° Chèque / Virement / Bordereau"))
        form.addRow(self.translator.translate_text("N° Pièce / Référence:"), self.txt_ref)

        self.txt_bank = QLineEdit()
        self.txt_bank.setPlaceholderText(self.translator.translate_text("ex: BNA, CPA, BEA, CCP..."))
        form.addRow(self.translator.translate_text("Banque Émettrice:"), self.txt_bank)

        self.txt_notes = QLineEdit()
        self.txt_notes.setPlaceholderText(self.translator.translate_text("Remarques éventuelles..."))
        form.addRow(self.translator.translate_text("Notes:"), self.txt_notes)

        layout.addLayout(form)

        # Buttons
        b_layout = QHBoxLayout()
        b_layout.addStretch()

        btn_cancel = QPushButton(self.translator.translate_text("Annuler"))
        btn_cancel.setObjectName("btnSecondary")
        btn_cancel.clicked.connect(self.reject)

        btn_save = QPushButton(self.translator.translate_text("Enregistrer Règlement"))
        btn_save.setObjectName("btnSuccess")
        btn_save.clicked.connect(self._validate_and_submit)

        b_layout.addWidget(btn_cancel)
        b_layout.addWidget(btn_save)
        layout.addLayout(b_layout)

        self._on_customer_changed()

    def _on_customer_changed(self):
        c_id = self.cb_customer.currentData()
        self.cb_invoice.clear()
        self.cb_invoice.addItem(self.translator.translate_text("Non lié / Acompte libre"), None)
        if c_id:
            invoices = [
                i for i in self.invoice_service.get_all_invoices()
                if i.customer_id == c_id and float(i.remaining_balance) > 0.01
            ]
            for inv in invoices:
                self.cb_invoice.addItem(
                    f"Facture #{inv.invoice_number} (Reste: {format_currency(inv.remaining_balance)})",
                    inv.id,
                )

    def _validate_and_submit(self):
        if self.cb_customer.currentData() is None:
            QMessageBox.warning(self, "Validation", "Veuillez choisir un client.")
            return
        if self.sp_amount.value() <= 0:
            QMessageBox.warning(self, "Validation", "Le montant doit être supérieur à zéro.")
            return
        self.accept()

    def get_data(self):
        q_d = self.dt_payment.date()
        p_date = date(q_d.year(), q_d.month(), q_d.day())
        return {
            "customer_id": self.cb_customer.currentData(),
            "invoice_id": self.cb_invoice.currentData(),
            "amount": self.sp_amount.value(),
            "payment_date": p_date,
            "payment_method": self.cb_method.currentText(),
            "reference_number": self.txt_ref.text().strip(),
            "bank_name": self.txt_bank.text().strip(),
            "notes": self.txt_notes.text().strip(),
        }


class PaymentsView(QWidget):
    """Customer Payments and Receipts Ledger View."""

    def __init__(
        self,
        payment_service: PaymentService,
        customer_service: CustomerService,
        invoice_service: InvoiceService,
        settings_service: SettingsService,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self.payment_service = payment_service
        self.customer_service = customer_service
        self.invoice_service = invoice_service
        self.settings_service = settings_service
        self.translator = get_translator()
        self.pdf_gen = PDFReportGenerator()

        self._setup_ui()
        self.refresh_data()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.header = PageHeader(
            title=self.translator.get("menu_payments"),
            subtitle="Registre des encaissements clients, imputation des factures et reçus de caisse",
            buttons=[
                ("Actualiser", "secondary", self.refresh_data),
                ("+ Encaisser Règlement / قبض دفعة", "success", self._open_add_dialog),
            ],
        )
        layout.addWidget(self.header)

        card = QFrame()
        card.setObjectName("cardContainer")
        c_layout = QVBoxLayout(card)
        c_layout.setContentsMargins(20, 16, 20, 16)
        c_layout.setSpacing(12)

        self.table = QTableWidget()
        self.table.setColumnCount(8)
        self.table.setHorizontalHeaderLabels([
            self.translator.translate_text("N° Reçu"),
            self.translator.translate_text("Date"),
            self.translator.translate_text("Client"),
            f"Montant ({self.settings_service.get_currency_code()})",
            "Mode de Paiement",
            self.translator.translate_text("N° Pièce / Réf"),
            self.translator.translate_text("Facture Liée"),
            self.translator.translate_text("Actions"),
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(7, QHeaderView.ResizeToContents)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        c_layout.addWidget(self.table)

        layout.addWidget(card)

    def refresh_data(self):
        payments = self.payment_service.get_all_payments()
        self.table.setRowCount(len(payments))

        for row, p in enumerate(payments):
            self.table.setItem(row, 0, QTableWidgetItem(p.payment_number))
            self.table.setItem(row, 1, QTableWidgetItem(str(p.payment_date)))
            self.table.setItem(row, 2, QTableWidgetItem(p.customer.name))

            amt_item = QTableWidgetItem(format_currency(p.amount))
            amt_item.setForeground(Qt.darkGreen)
            self.table.setItem(row, 3, amt_item)

            self.table.setItem(row, 4, QTableWidgetItem(p.payment_method))
            self.table.setItem(row, 5, QTableWidgetItem(p.reference_number or "-"))
            inv_str = p.invoice.invoice_number if p.invoice else "Acompte libre"
            self.table.setItem(row, 6, QTableWidgetItem(inv_str))

            btn_pdf = QPushButton(self.translator.translate_text("Reçu PDF"))
            btn_pdf.setObjectName("btnSecondary")
            btn_pdf.clicked.connect(lambda _, p_id=p.id: self._print_receipt_pdf(p_id))
            self.table.setCellWidget(row, 7, btn_pdf)

    def _open_add_dialog(self):
        dlg = PaymentDialog(
            customer_service=self.customer_service,
            invoice_service=self.invoice_service,
            parent=self,
        )
        if dlg.exec() == QDialog.Accepted:
            data = dlg.get_data()
            try:
                payment = self.payment_service.record_payment(
                    customer_id=data["customer_id"],
                    amount=data["amount"],
                    payment_method=data["payment_method"],
                    invoice_id=data["invoice_id"],
                    payment_date=data["payment_date"],
                    reference_number=data["reference_number"],
                    bank_name=data["bank_name"],
                    notes=data["notes"],
                )
                self.refresh_data()
                reply = QMessageBox.question(
                    self,
                    self.translator.translate_text("Paiement Enregistré"),
                    f"Reçu de versement #{payment.payment_number} ({format_currency(payment.amount)}) validé !\nImprimer le reçu PDF ?",
                    QMessageBox.Yes | QMessageBox.No,
                )
                if reply == QMessageBox.Yes:
                    self._print_receipt_pdf(payment.id)
            except Exception as err:
                QMessageBox.critical(self, "Erreur", str(err))

    def _print_receipt_pdf(self, payment_id: int):
        payment = self.payment_service.get_payment_by_id(payment_id)
        if not payment:
            return

        out_path, _ = QFileDialog.getSaveFileName(
            self,
            self.translator.translate_text("Enregistrer Reçu de Paiement PDF"),
            os.path.join(str(APP_PATHS.exports_dir), f"{payment.payment_number}.pdf"),
            "PDF Files (*.pdf)",
        )
        if out_path:
            try:
                os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
                company_info = self.settings_service.get_company_profile()
                self.pdf_gen.generate_recu_paiement(payment, out_path, company_info)
                if not os.path.isfile(out_path) or os.path.getsize(out_path) == 0:
                    raise RuntimeError("Le fichier PDF n'a pas été créé correctement.")
                QMessageBox.information(self, "Succès", f"Reçu PDF généré:\n{out_path}")
            except Exception as err:
                QMessageBox.critical(self, "Erreur PDF", f"Impossible de générer le reçu PDF : {err}")
