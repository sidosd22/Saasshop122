"""
Customers Management View
"""
import os
from typing import Optional
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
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
from frigo_gestion_pro.app.models.customer import Customer
from frigo_gestion_pro.app.reports.excel_exporter import ExcelExporter
from frigo_gestion_pro.app.reports.pdf_generator import PDFReportGenerator
from frigo_gestion_pro.app.services.customer_service import CustomerService
from frigo_gestion_pro.app.services.invoice_service import InvoiceService
from frigo_gestion_pro.app.services.payment_service import PaymentService
from frigo_gestion_pro.app.services.settings_service import SettingsService
from frigo_gestion_pro.app.ui.payments_view import PaymentDialog
from frigo_gestion_pro.app.ui.widgets.header import PageHeader
from frigo_gestion_pro.app.utils.helpers import format_currency


class CustomerDialog(QDialog):
    """Modal dialog for creating and editing customer profiles."""

    def __init__(self, customer: Optional[Customer] = None, parent=None):
        super().__init__(parent)
        self.translator = get_translator()
        self.customer = customer
        self.setWindowTitle(self.translator.translate_text("Fiche Client / بيانات الزبون"))
        self.setFixedSize(440, 380)

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        form = QFormLayout()
        form.setSpacing(8)

        self.txt_name = QLineEdit()
        self.txt_name.setPlaceholderText(self.translator.translate_text("Nom ou Raison Sociale"))
        form.addRow(self.translator.translate_text("Nom / Raison Sociale *:"), self.txt_name)

        self.txt_phone = QLineEdit()
        self.txt_phone.setPlaceholderText("0550 00 00 00")
        form.addRow(self.translator.translate_text("Téléphone:"), self.txt_phone)

        self.txt_company = QLineEdit()
        self.txt_company.setPlaceholderText(self.translator.translate_text("Nom Entreprise / Établissement"))
        form.addRow(self.translator.translate_text("Entreprise:"), self.txt_company)

        self.txt_nif = QLineEdit()
        self.txt_nif.setPlaceholderText(self.translator.translate_text("NIF / RC / Identifiant fiscal"))
        form.addRow(self.translator.translate_text("NIF / RC:"), self.txt_nif)

        self.txt_address = QLineEdit()
        self.txt_address.setPlaceholderText(self.translator.translate_text("Adresse géographique"))
        form.addRow(self.translator.translate_text("Adresse:"), self.txt_address)

        self.txt_email = QLineEdit()
        self.txt_email.setPlaceholderText(self.translator.translate_text("email@domaine.com"))
        form.addRow(self.translator.translate_text("Email:"), self.txt_email)

        self.txt_notes = QLineEdit()
        self.txt_notes.setPlaceholderText(self.translator.translate_text("Remarques éventuelles"))
        form.addRow(self.translator.translate_text("Notes:"), self.txt_notes)

        layout.addLayout(form)

        if customer:
            self.txt_name.setText(customer.name or "")
            self.txt_phone.setText(customer.phone or "")
            self.txt_company.setText(customer.company or "")
            self.txt_nif.setText(customer.tax_identifier or "")
            self.txt_address.setText(customer.address or "")
            self.txt_email.setText(customer.email or "")
            self.txt_notes.setText(customer.notes or "")

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        btn_cancel = QPushButton(self.translator.translate_text("Annuler"))
        btn_cancel.setObjectName("btnSecondary")
        btn_cancel.clicked.connect(self.reject)

        btn_save = QPushButton(self.translator.translate_text("Enregistrer"))
        btn_save.setObjectName("btnSuccess")
        btn_save.clicked.connect(self._validate_and_accept)

        btn_layout.addWidget(btn_cancel)
        btn_layout.addWidget(btn_save)
        layout.addLayout(btn_layout)

    def _validate_and_accept(self):
        if not self.txt_name.text().strip():
            QMessageBox.warning(self, self.translator.translate_text("Validation"), self.translator.translate_text("Le nom du client est obligatoire."))
            return
        self.accept()

    def get_data(self):
        return {
            "name": self.txt_name.text().strip(),
            "phone": self.txt_phone.text().strip(),
            "company": self.txt_company.text().strip(),
            "tax_identifier": self.txt_nif.text().strip(),
            "address": self.txt_address.text().strip(),
            "email": self.txt_email.text().strip(),
            "notes": self.txt_notes.text().strip(),
        }


class CustomersView(QWidget):
    """Customer Directory and Accounts Receivable Ledger View."""

    def __init__(
        self,
        customer_service: CustomerService,
        settings_service: SettingsService,
        payment_service: Optional[PaymentService] = None,
        invoice_service: Optional[InvoiceService] = None,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self.customer_service = customer_service
        self.settings_service = settings_service
        self.payment_service = payment_service
        self.invoice_service = invoice_service
        self.translator = get_translator()
        self.pdf_gen = PDFReportGenerator()

        self._setup_ui()
        self.refresh_data()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Header
        self.header = PageHeader(
            title=self.translator.get("menu_customers"),
            subtitle="Répertoire commercial des déposants, suivi des soldes et créances",
            buttons=[
                ("Imprimer Balances (PDF)", "secondary", self._export_balances_pdf),
                ("Exporter Excel", "secondary", self._export_excel),
                ("+ Nouveau Client / زبون جديد", "success", self._open_add_dialog),
            ],
        )
        layout.addWidget(self.header)

        # Search and Table Frame
        content_frame = QFrame()
        content_frame.setObjectName("cardContainer")
        c_layout = QVBoxLayout(content_frame)
        c_layout.setContentsMargins(20, 16, 20, 16)
        c_layout.setSpacing(12)

        # Search Bar
        s_layout = QHBoxLayout()
        self.txt_search = QLineEdit()
        self.txt_search.setPlaceholderText(self.translator.translate_text("Rechercher par nom, téléphone, entreprise, NIF..."))
        self.txt_search.textChanged.connect(self._handle_search)
        s_layout.addWidget(self.txt_search)

        btn_refresh = QPushButton(self.translator.translate_text("Rafraîchir"))
        btn_refresh.setObjectName("btnSecondary")
        btn_refresh.clicked.connect(self.refresh_data)
        s_layout.addWidget(btn_refresh)
        c_layout.addLayout(s_layout)

        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels([
            "ID",
            self.translator.translate_text("Nom / Raison Sociale"),
            self.translator.translate_text("Téléphone"),
            "Entreprise",
            "NIF / RC",
            f"Solde Dû ({self.settings_service.get_currency_code()})",
            self.translator.translate_text("Actions"),
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(6, QHeaderView.ResizeToContents)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        c_layout.addWidget(self.table)

        layout.addWidget(content_frame)

    def refresh_data(self):
        customers = self.customer_service.get_all_customers()
        self._populate_table(customers)

    def _handle_search(self, text: str):
        if text.strip():
            customers = self.customer_service.search_customers(text.strip())
        else:
            customers = self.customer_service.get_all_customers()
        self._populate_table(customers)

    def _populate_table(self, customers):
        self.table.setRowCount(len(customers))
        for row, c in enumerate(customers):
            self.table.setItem(row, 0, QTableWidgetItem(str(c.id)))
            self.table.setItem(row, 1, QTableWidgetItem(c.name))
            self.table.setItem(row, 2, QTableWidgetItem(c.phone or "-"))
            self.table.setItem(row, 3, QTableWidgetItem(c.company or "-"))
            self.table.setItem(row, 4, QTableWidgetItem(c.tax_identifier or "-"))

            # Calculate balance
            stmt = self.customer_service.get_customer_statement(c.id)
            bal_val = stmt.get("balance", 0.0)
            bal_item = QTableWidgetItem(format_currency(bal_val))
            if bal_val > 0:
                # Outstanding balances are warnings, but must remain readable on the dark theme.
                bal_item.setForeground(Qt.GlobalColor.red)
                balance_font = bal_item.font()
                balance_font.setBold(True)
                balance_font.setPointSize(max(balance_font.pointSize(), 11))
                bal_item.setFont(balance_font)
            self.table.setItem(row, 5, bal_item)

            # Action Buttons Cell
            act_widget = QWidget()
            act_layout = QHBoxLayout(act_widget)
            act_layout.setContentsMargins(4, 2, 4, 2)
            act_layout.setSpacing(4)

            btn_pay = QPushButton(self.translator.translate_text("Régler"))
            btn_pay.setObjectName("btnSuccess")
            btn_pay.setToolTip(self.translator.translate_text("Enregistrer le paiement du solde client"))
            if self.payment_service and self.invoice_service:
                btn_pay.clicked.connect(lambda _, cust_id=c.id: self._open_payment_dialog(cust_id))
                act_layout.addWidget(btn_pay)

            btn_edit = QPushButton(self.translator.translate_text("Modifier"))
            btn_edit.setObjectName("btnSecondary")
            btn_edit.clicked.connect(lambda _, cust_id=c.id: self._open_edit_dialog(cust_id))

            btn_del = QPushButton(self.translator.translate_text("Supprimer"))
            btn_del.setObjectName("btnDanger")
            btn_del.clicked.connect(lambda _, cust_id=c.id: self._delete_customer(cust_id))

            act_layout.addWidget(btn_edit)
            act_layout.addWidget(btn_del)
            self.table.setCellWidget(row, 6, act_widget)

    def _open_add_dialog(self):
        dlg = CustomerDialog(parent=self)
        if dlg.exec() == QDialog.Accepted:
            data = dlg.get_data()
            try:
                self.customer_service.create_customer(
                    name=data["name"],
                    phone=data["phone"],
                    company=data["company"],
                    tax_identifier=data["tax_identifier"],
                    address=data["address"],
                    email=data["email"],
                    notes=data["notes"],
                )
                self.refresh_data()
            except Exception as err:
                QMessageBox.critical(self, "Erreur", f"Échec de l'enregistrement: {err}")

    def _open_payment_dialog(self, customer_id: int):
        if not self.payment_service or not self.invoice_service:
            QMessageBox.warning(self, "Paiement", "Le module de paiement n'est pas disponible.")
            return
        statement = self.customer_service.get_customer_statement(customer_id)
        balance = float(statement.get("balance", 0.0) or 0.0)
        if balance <= 0.01:
            QMessageBox.information(self, "Paiement", "Ce client n'a aucun solde dû.")
            return
        dlg = PaymentDialog(self.customer_service, self.invoice_service, parent=self)
        for index in range(dlg.cb_customer.count()):
            if dlg.cb_customer.itemData(index) == customer_id:
                dlg.cb_customer.setCurrentIndex(index)
                break
        dlg.sp_amount.setMaximum(max(balance, 0.01))
        dlg.sp_amount.setValue(min(10000.0, balance))
        if dlg.exec() == QDialog.Accepted:
            try:
                self.payment_service.record_payment(**dlg.get_data(), operator_username="SYSTEM")
                self.refresh_data()
                QMessageBox.information(self, "Succès", "Le paiement a été enregistré et le solde a été actualisé.")
            except Exception as err:
                QMessageBox.critical(self, "Erreur", f"Échec de l'enregistrement du paiement: {err}")

    def _open_edit_dialog(self, customer_id: int):
        customer = self.customer_service.get_customer_by_id(customer_id)
        if not customer:
            return
        dlg = CustomerDialog(customer=customer, parent=self)
        if dlg.exec() == QDialog.Accepted:
            data = dlg.get_data()
            try:
                self.customer_service.update_customer(
                    customer_id=customer_id,
                    name=data["name"],
                    phone=data["phone"],
                    company=data["company"],
                    tax_identifier=data["tax_identifier"],
                    address=data["address"],
                    email=data["email"],
                    notes=data["notes"],
                )
                self.refresh_data()
            except Exception as err:
                QMessageBox.critical(self, "Erreur", f"Échec de la modification: {err}")

    def _delete_customer(self, customer_id: int):
        reply = QMessageBox.question(
            self,
            "Confirmation",
            "Êtes-vous sûr de vouloir supprimer ce client ?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply == QMessageBox.Yes:
            try:
                self.customer_service.delete_customer(customer_id)
                self.refresh_data()
            except Exception as err:
                QMessageBox.critical(self, "Erreur", str(err))

    def _export_balances_pdf(self):
        customers = self.customer_service.get_all_customers()
        # Add computed balances
        for c in customers:
            st = self.customer_service.get_customer_statement(c.id)
            c.balance = st.get("balance", 0.0)

        out_path, _ = QFileDialog.getSaveFileName(
            self, "Enregistrer État des Créances PDF", os.path.join(str(APP_PATHS.exports_dir), "etat_creances_clients.pdf"), "PDF Files (*.pdf)"
        )
        if out_path:
            company_info = self.settings_service.get_company_profile()
            self.pdf_gen.generate_customer_balances(customers, out_path, company_info)
            QMessageBox.information(self, "Succès", f"Document exporté avec succès:\n{out_path}")

    def _export_excel(self):
        customers = self.customer_service.get_all_customers()
        data = []
        for c in customers:
            st = self.customer_service.get_customer_statement(c.id)
            data.append({
                "ID": c.id,
                "Nom": c.name,
                "Téléphone": c.phone or "",
                "Entreprise": c.company or "",
                "NIF/RC": c.tax_identifier or "",
                f"Solde Dû ({self.settings_service.get_currency_code()})": st.get("balance", 0.0),
            })
        out_path, _ = QFileDialog.getSaveFileName(
            self, "Exporter Clients Excel", os.path.join(str(APP_PATHS.exports_dir), "clients.xlsx"), "Excel Files (*.xlsx)"
        )
        if out_path:
            ExcelExporter.export_to_excel(
                data,
                headers=["ID", "Nom", "Téléphone", "Entreprise", "NIF/RC", f"Solde Dû ({self.settings_service.get_currency_code()})"],
                output_path=out_path,
                sheet_name="Clients",
            )
            QMessageBox.information(self, "Succès", f"Fichier Excel exporté avec succès:\n{out_path}")
