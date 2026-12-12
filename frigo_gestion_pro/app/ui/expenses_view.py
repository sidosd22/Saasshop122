"""
Expenses and Cost Outflow View
"""
from datetime import date
from typing import Optional
from PySide6.QtCore import QDate, Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDateEdit,
    QDialog,
    QDoubleSpinBox,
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
from frigo_gestion_pro.app.i18n.translator import get_translator
from frigo_gestion_pro.app.models.expense import ExpenseCategory
from frigo_gestion_pro.app.services.expense_service import ExpenseService
from frigo_gestion_pro.app.ui.widgets.header import PageHeader
from frigo_gestion_pro.app.utils.helpers import format_currency, currency_label


class ExpenseDialog(QDialog):
    """Wizard for recording operating expenses and facility charges."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.translator = get_translator()
        self.setWindowTitle(self.translator.translate_text("Nouvelle Dépense / تسجيل مصروف"))
        self.setFixedSize(420, 360)

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        form = QFormLayout()
        form.setSpacing(8)

        self.cb_category = QComboBox()
        for cat in ExpenseCategory:
            self.cb_category.addItem(cat.value, cat.value)
        form.addRow(self.translator.translate_text("Catégorie *:"), self.cb_category)

        self.sp_amount = QDoubleSpinBox()
        self.sp_amount.setRange(0.01, 100000000.0)
        self.sp_amount.setDecimals(2)
        self.sp_amount.setSuffix(f" {currency_label()}")
        self.sp_amount.setValue(5000.0)
        form.addRow(self.translator.translate_text("Montant *:"), self.sp_amount)

        self.dt_date = QDateEdit()
        self.dt_date.setCalendarPopup(True)
        self.dt_date.setDate(QDate.currentDate())
        form.addRow(self.translator.translate_text("Date Dépense:"), self.dt_date)

        self.txt_desc = QLineEdit()
        self.txt_desc.setPlaceholderText(self.translator.translate_text("ex: Facture Sonelgaz Électricité Février"))
        form.addRow(self.translator.translate_text("Motif / Description *:"), self.txt_desc)

        self.txt_recipient = QLineEdit()
        self.txt_recipient.setPlaceholderText(self.translator.translate_text("Bénéficiaire / Fournisseur"))
        form.addRow(self.translator.translate_text("Bénéficiaire:"), self.txt_recipient)

        self.cb_method = QComboBox()
        self.cb_method.addItems(["ESPECES", "CHEQUE", "VIREMENT", "CARTE_BANCAIRE"])
        form.addRow(self.translator.translate_text("Mode de Paiement:"), self.cb_method)

        self.txt_ref = QLineEdit()
        self.txt_ref.setPlaceholderText(self.translator.translate_text("N° Facture / Reçu pièce comptable"))
        form.addRow(self.translator.translate_text("Réf / N° Pièce:"), self.txt_ref)

        layout.addLayout(form)

        b_layout = QHBoxLayout()
        b_layout.addStretch()

        btn_cancel = QPushButton(self.translator.translate_text("Annuler"))
        btn_cancel.setObjectName("btnSecondary")
        btn_cancel.clicked.connect(self.reject)

        btn_save = QPushButton(self.translator.translate_text("Enregistrer"))
        btn_save.setObjectName("btnSuccess")
        btn_save.clicked.connect(self._validate_and_submit)

        b_layout.addWidget(btn_cancel)
        b_layout.addWidget(btn_save)
        layout.addLayout(b_layout)

    def _validate_and_submit(self):
        if not self.txt_desc.text().strip():
            QMessageBox.warning(self, "Validation", "La description est obligatoire.")
            return
        if self.sp_amount.value() <= 0:
            QMessageBox.warning(self, "Validation", "Le montant doit être valide.")
            return
        self.accept()

    def get_data(self):
        q_d = self.dt_date.date()
        e_date = date(q_d.year(), q_d.month(), q_d.day())
        return {
            "category": self.cb_category.currentText(),
            "amount": self.sp_amount.value(),
            "expense_date": e_date,
            "description": self.txt_desc.text().strip(),
            "recipient": self.txt_recipient.text().strip(),
            "payment_method": self.cb_method.currentText(),
            "reference_number": self.txt_ref.text().strip(),
        }


class ExpensesView(QWidget):
    """Warehouse Charges and Operating Expenses Management View."""

    def __init__(self, expense_service: ExpenseService, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.expense_service = expense_service
        self.translator = get_translator()

        self._setup_ui()
        self.refresh_data()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.header = PageHeader(
            title=self.translator.get("menu_expenses"),
            subtitle="Suivi des charges d'exploitation, électricité Sonelgaz, maintenance et fournitures",
            buttons=[
                ("Actualiser", "secondary", self.refresh_data),
                ("+ Enregistrer Dépense / تسجيل مصروف", "success", self._open_add_dialog),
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
            self.translator.translate_text("N° Dépense"),
            self.translator.translate_text("Date"),
            self.translator.translate_text("Catégorie"),
            self.translator.translate_text("Description"),
            self.translator.translate_text("Bénéficiaire"),
            f"Montant ({currency_label()})",
            "Mode",
            self.translator.translate_text("Actions"),
        ])
        table_header = self.table.horizontalHeader()
        table_header.setSectionResizeMode(QHeaderView.Interactive)
        table_header.setMinimumHeight(42)
        table_header.setDefaultAlignment(Qt.AlignCenter)
        self.table.verticalHeader().setDefaultSectionSize(42)
        self.table.setMinimumHeight(300)
        self.table.setStyleSheet("QTableWidget { font-size: 11pt; } QHeaderView::section { font-size: 11pt; font-weight: 700; padding: 8px 6px; }")
        for col, width in enumerate([125, 120, 145, 230, 170, 155, 145, 120]):
            self.table.setColumnWidth(col, width)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        c_layout.addWidget(self.table)

        layout.addWidget(card)

    def refresh_data(self):
        expenses = self.expense_service.get_all_expenses()
        self.table.setRowCount(len(expenses))

        for row, e in enumerate(expenses):
            self.table.setItem(row, 0, QTableWidgetItem(e.expense_number))
            self.table.setItem(row, 1, QTableWidgetItem(str(e.expense_date)))
            self.table.setItem(row, 2, QTableWidgetItem(e.category))
            self.table.setItem(row, 3, QTableWidgetItem(e.description))
            self.table.setItem(row, 4, QTableWidgetItem(e.recipient or "-"))

            amt_item = QTableWidgetItem(format_currency(e.amount))
            amt_item.setForeground(Qt.GlobalColor.white)
            amt_item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            self.table.setItem(row, 5, amt_item)

            self.table.setItem(row, 6, QTableWidgetItem(e.payment_method))

            btn_del = QPushButton(self.translator.translate_text("Supprimer"))
            btn_del.setObjectName("btnDanger")
            btn_del.setMinimumWidth(105)
            btn_del.setMinimumHeight(32)
            btn_del.clicked.connect(lambda _, e_id=e.id: self._delete_expense(e_id))
            self.table.setCellWidget(row, 7, btn_del)

    def _open_add_dialog(self):
        dlg = ExpenseDialog(parent=self)
        if dlg.exec() == QDialog.Accepted:
            data = dlg.get_data()
            try:
                self.expense_service.record_expense(
                    category=data["category"],
                    amount=data["amount"],
                    description=data["description"],
                    expense_date=data["expense_date"],
                    recipient=data["recipient"],
                    payment_method=data["payment_method"],
                    reference_number=data["reference_number"],
                )
                self.refresh_data()
            except Exception as err:
                QMessageBox.critical(self, "Erreur", str(err))

    def _delete_expense(self, expense_id: int):
        reply = QMessageBox.question(
            self, "Confirmation", "Voulez-vous supprimer cette dépense ?", QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            try:
                self.expense_service.delete_expense(expense_id)
                self.refresh_data()
            except Exception as err:
                QMessageBox.critical(self, "Erreur", str(err))
