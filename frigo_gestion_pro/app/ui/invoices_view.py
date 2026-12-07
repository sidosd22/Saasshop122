"""
Invoices & Billing Management View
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
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)
from frigo_gestion_pro.app.config.settings import APP_PATHS
from frigo_gestion_pro.app.i18n.translator import get_translator
from frigo_gestion_pro.app.models.invoice import InvoiceStatus
from frigo_gestion_pro.app.reports.pdf_generator import PDFReportGenerator
from frigo_gestion_pro.app.services.customer_service import CustomerService
from frigo_gestion_pro.app.services.invoice_service import InvoiceService
from frigo_gestion_pro.app.services.payment_service import PaymentService
from frigo_gestion_pro.app.services.settings_service import SettingsService
from frigo_gestion_pro.app.ui.widgets.header import PageHeader
from frigo_gestion_pro.app.utils.helpers import format_currency


class InvoiceDialog(QDialog):
    """Wizard for drafting manual commercial invoices."""

    def __init__(
        self,
        customer_service: CustomerService,
        settings_service: SettingsService,
        parent=None,
    ):
        super().__init__(parent)
        self.translator = get_translator()
        self.customer_service = customer_service
        self.settings_service = settings_service

        self.setWindowTitle(self.translator.translate_text("Nouvelle Facture Commerciale / فاتورة جديدة"))
        self.resize(700, 480)

        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        # Header Info
        info_frame = QFrame()
        info_frame.setObjectName("cardContainer")
        i_layout = QHBoxLayout(info_frame)
        i_layout.setSpacing(12)

        # Customer
        c_box = QVBoxLayout()
        c_box.addWidget(QLabel(self.translator.translate_text("Client / Raison Sociale *:")))
        self.cb_customer = QComboBox()
        for c in self.customer_service.get_all_customers():
            self.cb_customer.addItem(f"{c.name}", c.id)
        c_box.addWidget(self.cb_customer)
        i_layout.addLayout(c_box)

        # Issue Date
        d_box = QVBoxLayout()
        d_box.addWidget(QLabel(self.translator.translate_text("Date d'Émission:")))
        self.dt_issue = QDateEdit()
        self.dt_issue.setCalendarPopup(True)
        self.dt_issue.setDate(QDate.currentDate())
        d_box.addWidget(self.dt_issue)
        i_layout.addLayout(d_box)

        # Tax Rate
        t_box = QVBoxLayout()
        t_box.addWidget(QLabel(self.translator.translate_text("TVA (%):")))
        self.sp_tax = QDoubleSpinBox()
        self.sp_tax.setRange(0.0, 50.0)
        self.sp_tax.setDecimals(1)
        self.sp_tax.setValue(self.settings_service.get_tax_rate())
        t_box.addWidget(self.sp_tax)
        i_layout.addLayout(t_box)

        layout.addWidget(info_frame)

        # Items Table
        i_head = QHBoxLayout()
        lines_title = self.translator.translate_text("Lignes de Prestation / Facturation:")
        i_head.addWidget(QLabel(f"<b>{lines_title}</b>"))
        i_head.addStretch()

        btn_add = QPushButton(self.translator.translate_text("+ Ajouter Ligne"))
        btn_add.setObjectName("btnSecondary")
        btn_add.clicked.connect(self._add_row)
        i_head.addWidget(btn_add)
        layout.addLayout(i_head)

        self.tbl_items = QTableWidget()
        self.tbl_items.setColumnCount(4)
        self.tbl_items.setHorizontalHeaderLabels([
            self.translator.translate_text("Désignation Prestation"),
            self.translator.translate_text("Quantité"),
            f"Prix Unitaire HT ({self.settings_service.get_currency_code()})",
            self.translator.translate_text("Actions"),
        ])
        self.tbl_items.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.tbl_items.horizontalHeader().setSectionResizeMode(1, QHeaderView.Fixed)
        self.tbl_items.horizontalHeader().setSectionResizeMode(2, QHeaderView.Fixed)
        self.tbl_items.horizontalHeader().setSectionResizeMode(3, QHeaderView.Fixed)
        self.tbl_items.setColumnWidth(1, 125)
        self.tbl_items.setColumnWidth(2, 190)
        self.tbl_items.setColumnWidth(3, 78)
        self.tbl_items.verticalHeader().setDefaultSectionSize(46)
        self.tbl_items.setAlternatingRowColors(True)
        layout.addWidget(self.tbl_items)

        self._add_row()

        # Notes
        self.txt_notes = QLineEdit()
        self.txt_notes.setPlaceholderText(self.translator.translate_text("Notes / Modalités de règlement..."))
        layout.addWidget(self.txt_notes)

        # Buttons
        b_layout = QHBoxLayout()
        b_layout.addStretch()

        btn_cancel = QPushButton(self.translator.translate_text("Annuler"))
        btn_cancel.setObjectName("btnSecondary")
        btn_cancel.clicked.connect(self.reject)

        btn_save = QPushButton(self.translator.translate_text("Émettre la Facture"))
        btn_save.setObjectName("btnSuccess")
        btn_save.clicked.connect(self._validate_and_submit)

        b_layout.addWidget(btn_cancel)
        b_layout.addWidget(btn_save)
        layout.addLayout(b_layout)

    def _add_row(self):
        r = self.tbl_items.rowCount()
        self.tbl_items.insertRow(r)

        txt_desc = QLineEdit("Prestation d'entreposage frigorifique")
        txt_desc.setMinimumHeight(34)
        txt_desc.setStyleSheet("QLineEdit { background-color: #0B2947; color: #FFFFFF; border: 2px solid #347397; border-radius: 6px; padding: 5px 8px; font-size: 12px; } QLineEdit:focus { border-color: #45D6E2; }")
        self.tbl_items.setCellWidget(r, 0, txt_desc)

        sp_qty = QDoubleSpinBox()
        sp_qty.setRange(0.01, 1000000.0)
        sp_qty.setValue(1.0)
        sp_qty.setMinimumHeight(34)
        sp_qty.setStyleSheet("QDoubleSpinBox { background-color: #0B2947; color: #FFFFFF; border: 2px solid #347397; border-radius: 6px; padding: 5px 6px; font-size: 12px; } QDoubleSpinBox:focus { border-color: #45D6E2; }")
        self.tbl_items.setCellWidget(r, 1, sp_qty)

        sp_price = QDoubleSpinBox()
        sp_price.setRange(0.0, 10000000.0)
        sp_price.setValue(10000.0)
        sp_price.setMinimumHeight(34)
        sp_price.setStyleSheet("QDoubleSpinBox { background-color: #0B2947; color: #FFFFFF; border: 2px solid #347397; border-radius: 6px; padding: 5px 6px; font-size: 12px; } QDoubleSpinBox:focus { border-color: #45D6E2; }")
        self.tbl_items.setCellWidget(r, 2, sp_price)

        btn_del = QPushButton(self.translator.translate_text("حذف"))
        btn_del.setObjectName("btnDanger")
        btn_del.setMinimumHeight(34)
        btn_del.setStyleSheet("QPushButton#btnDanger { background-color: #C94763; color: #FFFFFF; border: 2px solid #F0788A; border-radius: 6px; padding: 4px 8px; font-size: 11px; font-weight: bold; } QPushButton#btnDanger:hover { background-color: #E05A72; }")
        btn_del.clicked.connect(lambda _, row=r: self.tbl_items.removeRow(self.tbl_items.currentRow()))
        self.tbl_items.setCellWidget(r, 3, btn_del)

    def _validate_and_submit(self):
        if self.cb_customer.currentData() is None:
            QMessageBox.warning(self, "Validation", "Veuillez choisir un client.")
            return
        if self.tbl_items.rowCount() == 0:
            QMessageBox.warning(self, "Validation", "Veuillez ajouter au moins une ligne.")
            return
        self.accept()

    def get_data(self):
        items = []
        for r in range(self.tbl_items.rowCount()):
            desc = self.tbl_items.cellWidget(r, 0).text().strip()
            qty = self.tbl_items.cellWidget(r, 1).value()
            u_price = self.tbl_items.cellWidget(r, 2).value()
            items.append({"description": desc, "quantity": qty, "unit_price": u_price})

        q_date = self.dt_issue.date()
        issue_d = date(q_date.year(), q_date.month(), q_date.day())

        return {
            "customer_id": self.cb_customer.currentData(),
            "issue_date": issue_d,
            "tax_rate": self.sp_tax.value(),
            "notes": self.txt_notes.text().strip(),
            "items": items,
        }


class InvoicesView(QWidget):
    """Invoices Directory & Billing Ledger View."""

    def __init__(
        self,
        invoice_service: InvoiceService,
        customer_service: CustomerService,
        settings_service: SettingsService,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self.invoice_service = invoice_service
        self.customer_service = customer_service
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
            title=self.translator.get("menu_invoices"),
            subtitle="Facturation des prestations d'entreposage, suivi des statuts d'encaissement et TVA",
            buttons=[
                ("Actualiser", "secondary", self.refresh_data),
                ("+ Nouvelle Facture / فاتورة جديدة", "success", self._open_add_dialog),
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
            "N° Facture",
            self.translator.translate_text("Date Émission"),
            self.translator.translate_text("Client"),
            f"Total HT ({self.settings_service.get_currency_code()})",
            f"Total TTC ({self.settings_service.get_currency_code()})",
            f"Payé ({self.settings_service.get_currency_code()})",
            self.translator.translate_text("Statut"),
            self.translator.translate_text("Actions"),
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(7, QHeaderView.ResizeToContents)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        c_layout.addWidget(self.table)

        layout.addWidget(card)

    def refresh_data(self):
        invoices = self.invoice_service.get_all_invoices()
        self.table.setRowCount(len(invoices))

        for row, inv in enumerate(invoices):
            self.table.setItem(row, 0, QTableWidgetItem(inv.invoice_number))
            self.table.setItem(row, 1, QTableWidgetItem(str(inv.issue_date)))
            self.table.setItem(row, 2, QTableWidgetItem(inv.customer.name))
            self.table.setItem(row, 3, QTableWidgetItem(format_currency(inv.subtotal)))
            self.table.setItem(row, 4, QTableWidgetItem(format_currency(inv.total_amount)))
            self.table.setItem(row, 5, QTableWidgetItem(format_currency(inv.paid_amount)))

            # Status with color
            st_item = QTableWidgetItem(inv.status)
            if inv.status == InvoiceStatus.PAID.value:
                st_item.setForeground(Qt.darkGreen)
            elif inv.status == InvoiceStatus.PARTIALLY_PAID.value:
                st_item.setForeground(Qt.darkYellow)
            elif inv.status == InvoiceStatus.CANCELLED.value:
                st_item.setForeground(Qt.gray)
            self.table.setItem(row, 6, st_item)

            btn_pdf = QPushButton(self.translator.translate_text("Imprimer Facture (PDF)"))
            btn_pdf.setObjectName("btnSecondary")
            btn_pdf.clicked.connect(lambda _, inv_num=inv.invoice_number: self._print_pdf(inv_num))
            self.table.setCellWidget(row, 7, btn_pdf)

    def _open_add_dialog(self):
        dlg = InvoiceDialog(
            customer_service=self.customer_service,
            settings_service=self.settings_service,
            parent=self,
        )
        if dlg.exec() == QDialog.Accepted:
            data = dlg.get_data()
            try:
                inv = self.invoice_service.create_invoice(
                    customer_id=data["customer_id"],
                    items_data=data["items"],
                    issue_date=data["issue_date"],
                    tax_rate=data["tax_rate"],
                    notes=data["notes"],
                )
                self.refresh_data()
                reply = QMessageBox.question(
                    self,
                    "Facture Émise",
                    f"Facture #{inv.invoice_number} ({format_currency(inv.total_amount)} TTC) enregistrée !\nImprimer le document PDF ?",
                    QMessageBox.Yes | QMessageBox.No,
                )
                if reply == QMessageBox.Yes:
                    self._print_pdf(inv.invoice_number)
            except Exception as err:
                QMessageBox.critical(self, "Erreur", str(err))

    def _print_pdf(self, invoice_number: str):
        invoice = self.invoice_service.get_invoice_by_number(invoice_number)
        if not invoice:
            return

        out_path, _ = QFileDialog.getSaveFileName(
            self,
            "Enregistrer Facture PDF",
            os.path.join(str(APP_PATHS.exports_dir), f"{invoice_number}.pdf"),
            "PDF Files (*.pdf)",
        )
        if out_path:
            company_info = self.settings_service.get_company_profile()
            self.pdf_gen.generate_invoice(invoice, out_path, company_info)
            QMessageBox.information(self, "Succès", f"Facture générée avec succès:\n{out_path}")
