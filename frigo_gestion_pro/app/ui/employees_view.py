"""
Employees Directory and Wage/Payroll Management View
"""
import os
from datetime import date
from typing import Optional
from PySide6.QtCore import QDate, Qt
from PySide6.QtGui import QColor, QFont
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
from frigo_gestion_pro.app.models.employee import Employee
from frigo_gestion_pro.app.reports.pdf_generator import PDFReportGenerator
from frigo_gestion_pro.app.services.employee_service import EmployeeService
from frigo_gestion_pro.app.services.settings_service import SettingsService
from frigo_gestion_pro.app.ui.widgets.header import PageHeader
from frigo_gestion_pro.app.utils.helpers import format_currency, currency_label


class EmployeeDialog(QDialog):
    """Wizard for adding/editing warehouse employees."""

    def __init__(self, employee: Optional[Employee] = None, parent=None):
        super().__init__(parent)
        self.employee = employee
        self.translator = get_translator()
        self.setWindowTitle(self.translator.translate_text("Fiche Salarié / بيانات الموظف"))
        self.setFixedSize(420, 360)

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        form = QFormLayout()
        form.setSpacing(8)

        self.txt_first = QLineEdit()
        self.txt_first.setPlaceholderText(self.translator.translate_text("Prénom"))
        form.addRow(self.translator.translate_text("Prénom *:"), self.txt_first)

        self.txt_last = QLineEdit()
        self.txt_last.setPlaceholderText(self.translator.translate_text("Nom"))
        form.addRow(self.translator.translate_text("Nom *:"), self.txt_last)

        self.cb_pos = QComboBox()
        self.cb_pos.setEditable(True)
        self.cb_pos.addItems([
            self.translator.translate_text("Magasinier Frigoriste"),
            self.translator.translate_text("Opérateur Cariste"),
            self.translator.translate_text("Agent de Pesage"),
            self.translator.translate_text("Technicien Froid"),
            self.translator.translate_text("Gardien de Nuit"),
            self.translator.translate_text("Comptable / Facturier"),
            self.translator.translate_text("Responsable Logistique"),
        ])
        form.addRow(self.translator.translate_text("Poste / Fonction *:"), self.cb_pos)

        self.txt_phone = QLineEdit()
        self.txt_phone.setPlaceholderText(self.translator.translate_text("0550 00 00 00"))
        form.addRow(self.translator.translate_text("Téléphone:"), self.txt_phone)

        self.sp_salary = QDoubleSpinBox()
        self.sp_salary.setRange(0.0, 1000000.0)
        self.sp_salary.setDecimals(2)
        self.sp_salary.setSuffix(f" {currency_label()}")
        self.sp_salary.setValue(40000.0)
        form.addRow(self.translator.translate_text("Salaire de Base:"), self.sp_salary)

        self.cb_freq = QComboBox()
        self.cb_freq.addItems(["MENSUEL", "JOURNALIER", "QUINZAINE", "A_LA_TACHE"])
        form.addRow(self.translator.translate_text("Fréquence Paie:"), self.cb_freq)

        self.txt_notes = QLineEdit()
        self.txt_notes.setPlaceholderText(self.translator.translate_text("Notes..."))
        form.addRow(self.translator.translate_text("Notes:"), self.txt_notes)

        layout.addLayout(form)

        if employee:
            self.txt_first.setText(employee.first_name)
            self.txt_last.setText(employee.last_name)
            self.cb_pos.setCurrentText(employee.position)
            self.txt_phone.setText(employee.phone or "")
            self.sp_salary.setValue(float(employee.base_salary))
            self.cb_freq.setCurrentText(employee.payment_frequency)
            self.txt_notes.setText(employee.notes or "")

        b_layout = QHBoxLayout()
        b_layout.addStretch()

        btn_cancel = QPushButton(self.translator.translate_text("Annuler"))
        btn_cancel.setObjectName("btnSecondary")
        btn_cancel.clicked.connect(self.reject)

        btn_save = QPushButton(self.translator.translate_text("Enregistrer"))
        btn_save.setObjectName("btnSuccess")
        btn_save.clicked.connect(self._validate)

        b_layout.addWidget(btn_cancel)
        b_layout.addWidget(btn_save)
        layout.addLayout(b_layout)

    def _validate(self):
        if not self.txt_first.text().strip() or not self.txt_last.text().strip():
            QMessageBox.warning(self, self.translator.translate_text("Validation"), self.translator.translate_text("Nom et prénom obligatoires."))
            return
        self.accept()

    def get_data(self):
        return {
            "first_name": self.txt_first.text().strip(),
            "last_name": self.txt_last.text().strip(),
            "position": self.cb_pos.currentText().strip(),
            "phone": self.txt_phone.text().strip(),
            "base_salary": self.sp_salary.value(),
            "payment_frequency": self.cb_freq.currentText(),
            "notes": self.txt_notes.text().strip(),
        }


class SalaryPaymentDialog(QDialog):
    """Wizard for salary payment or advance on wage."""

    def __init__(self, employee: Employee, parent=None):
        super().__init__(parent)
        self.employee = employee
        self.translator = get_translator()
        self.setWindowTitle(self.translator.translate_text("Paiement Salaire / Avance") + f" - {employee.first_name} {employee.last_name}")
        self.setFixedSize(400, 320)

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        form = QFormLayout()
        form.setSpacing(8)

        self.cb_type = QComboBox()
        self.cb_type.addItem(self.translator.translate_text("Paiement Salaire Périodique"), False)
        self.cb_type.addItem(self.translator.translate_text("Avance sur Salaire (Dette Ouvrier)"), True)
        form.addRow(self.translator.translate_text("Type de Règlement:"), self.cb_type)

        self.sp_amount = QDoubleSpinBox()
        self.sp_amount.setRange(100.0, 1000000.0)
        self.sp_amount.setDecimals(2)
        self.sp_amount.setSuffix(f" {currency_label()}")
        self.sp_amount.setValue(float(employee.base_salary) if employee.base_salary > 0 else 5000.0)
        form.addRow(self.translator.translate_text("Montant Versé *:"), self.sp_amount)

        self.dt_pay = QDateEdit()
        self.dt_pay.setCalendarPopup(True)
        self.dt_pay.setDate(QDate.currentDate())
        form.addRow(self.translator.translate_text("Date de Versement:"), self.dt_pay)

        self.cb_mode = QComboBox()
        self.cb_mode.addItems(["ESPECES", "VIREMENT", "CHEQUE"])
        form.addRow(self.translator.translate_text("Mode de Paiement:"), self.cb_mode)

        self.txt_notes = QLineEdit()
        self.txt_notes.setPlaceholderText(self.translator.translate_text("ex: Salaire du mois en cours"))
        form.addRow(self.translator.translate_text("Motif / Note:"), self.txt_notes)

        layout.addLayout(form)

        b_layout = QHBoxLayout()
        b_layout.addStretch()

        btn_cancel = QPushButton(self.translator.translate_text("Annuler"))
        btn_cancel.setObjectName("btnSecondary")
        btn_cancel.clicked.connect(self.reject)

        btn_save = QPushButton(self.translator.translate_text("Valider le Versement"))
        btn_save.setObjectName("btnSuccess")
        btn_save.clicked.connect(self.accept)

        b_layout.addWidget(btn_cancel)
        b_layout.addWidget(btn_save)
        layout.addLayout(b_layout)

    def get_data(self):
        q_d = self.dt_pay.date()
        p_date = date(q_d.year(), q_d.month(), q_d.day())
        return {
            "is_advance": self.cb_type.currentData(),
            "amount": self.sp_amount.value(),
            "payment_date": p_date,
            "payment_method": self.cb_mode.currentText(),
            "notes": self.txt_notes.text().strip(),
        }


class EmployeesView(QWidget):
    """Workforce Administration & Wage Advances View."""

    def __init__(
        self,
        employee_service: EmployeeService,
        settings_service: SettingsService,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self.employee_service = employee_service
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
            title=self.translator.get("menu_employees"),
            subtitle=self.translator.translate_text("Gestion du personnel, suivi des avances sur salaires et bulletins de versement"),
            buttons=[
                (self.translator.translate_text("Actualiser"), "secondary", self.refresh_data),
                (self.translator.translate_text("+ Nouveau Salarié / موظف جديد"), "success", self._open_add_dialog),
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
            "ID",
            self.translator.translate_text("Nom & Prénom"),
            "Poste / Fonction",
            self.translator.translate_text("Téléphone"),
            f"Salaire Base ({currency_label()})",
            "Avances en Cours (Dette)",
            self.translator.translate_text("Fréquence"),
            self.translator.translate_text("Actions"),
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(7, QHeaderView.ResizeToContents)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        c_layout.addWidget(self.table)

        layout.addWidget(card)

    def refresh_data(self):
        employees = self.employee_service.get_all_employees()
        self.table.setRowCount(len(employees))

        for row, emp in enumerate(employees):
            self.table.setItem(row, 0, QTableWidgetItem(str(emp.id)))
            self.table.setItem(row, 1, QTableWidgetItem(f"{emp.first_name} {emp.last_name}"))
            self.table.setItem(row, 2, QTableWidgetItem(emp.position))
            self.table.setItem(row, 3, QTableWidgetItem(emp.phone or "-"))
            self.table.setItem(row, 4, QTableWidgetItem(format_currency(emp.base_salary)))

            debt_item = QTableWidgetItem(format_currency(emp.worker_debt))
            if emp.worker_debt > 0:
                debt_item.setForeground(QColor("#FCA5A5"))
                debt_item.setData(Qt.FontRole, QFont("Segoe UI", 11, QFont.Weight.Bold))
            self.table.setItem(row, 5, debt_item)

            self.table.setItem(row, 6, QTableWidgetItem(emp.payment_frequency))

            act_w = QWidget()
            act_l = QHBoxLayout(act_w)
            act_l.setContentsMargins(4, 2, 4, 2)
            act_l.setSpacing(4)

            btn_pay = QPushButton(self.translator.translate_text("Verser Salaire / Avance"))
            btn_pay.setObjectName("btnSuccess")
            btn_pay.clicked.connect(lambda _, e_id=emp.id: self._open_salary_dialog(e_id))

            btn_edit = QPushButton(self.translator.translate_text("Modifier"))
            btn_edit.setObjectName("btnSecondary")
            btn_edit.clicked.connect(lambda _, e_id=emp.id: self._open_edit_dialog(e_id))

            btn_del = QPushButton(self.translator.translate_text("Supprimer"))
            btn_del.setObjectName("btnDanger")
            btn_del.clicked.connect(lambda _, e_id=emp.id: self._delete_employee(e_id))

            act_l.addWidget(btn_pay)
            act_l.addWidget(btn_edit)
            act_l.addWidget(btn_del)
            self.table.setCellWidget(row, 7, act_w)

    def _open_add_dialog(self):
        dlg = EmployeeDialog(parent=self)
        if dlg.exec() == QDialog.Accepted:
            data = dlg.get_data()
            try:
                self.employee_service.create_employee(
                    first_name=data["first_name"],
                    last_name=data["last_name"],
                    position=data["position"],
                    phone=data["phone"],
                    base_salary=data["base_salary"],
                    payment_frequency=data["payment_frequency"],
                    notes=data["notes"],
                )
                self.refresh_data()
            except Exception as err:
                QMessageBox.critical(self, "Erreur", str(err))

    def _open_edit_dialog(self, employee_id: int):
        emp = self.employee_service.get_employee_by_id(employee_id)
        if not emp:
            return
        dlg = EmployeeDialog(employee=emp, parent=self)
        if dlg.exec() == QDialog.Accepted:
            data = dlg.get_data()
            try:
                self.employee_service.update_employee(
                    employee_id=employee_id,
                    first_name=data["first_name"],
                    last_name=data["last_name"],
                    position=data["position"],
                    phone=data["phone"],
                    base_salary=data["base_salary"],
                    payment_frequency=data["payment_frequency"],
                    notes=data["notes"],
                )
                self.refresh_data()
            except Exception as err:
                QMessageBox.critical(self, "Erreur", str(err))

    def _open_salary_dialog(self, employee_id: int):
        emp = self.employee_service.get_employee_by_id(employee_id)
        if not emp:
            return
        dlg = SalaryPaymentDialog(employee=emp, parent=self)
        if dlg.exec() == QDialog.Accepted:
            data = dlg.get_data()
            try:
                res = self.employee_service.record_salary_or_advance(
                    employee_id=employee_id,
                    amount=data["amount"],
                    is_advance=data["is_advance"],
                    payment_date=data["payment_date"],
                    payment_method=data["payment_method"],
                    notes=data["notes"],
                )
                self.refresh_data()

                reply = QMessageBox.question(
                    self,
                    self.translator.translate_text("Versement Effectué"),
                    f"Règlement de {format_currency(res['amount'])} enregistré avec succès !\nImprimer le bulletin / bon de caisse ?",
                    QMessageBox.Yes | QMessageBox.No,
                )
                if reply == QMessageBox.Yes:
                    self._print_salary_slip_pdf(res)
            except Exception as err:
                QMessageBox.critical(self, "Erreur", str(err))

    def _print_salary_slip_pdf(self, payment_info: dict):
        out_path, _ = QFileDialog.getSaveFileName(
            self,
            "Enregistrer Bulletin de Paie PDF",
            os.path.join(str(APP_PATHS.exports_dir), f"bulletin_paie_{payment_info['employee_id']}.pdf"),
            "PDF Files (*.pdf)",
        )
        if out_path:
            company_info = self.settings_service.get_company_profile()
            self.pdf_gen.generate_salary_slip(payment_info, out_path, company_info)
            QMessageBox.information(self, "Succès", f"Bulletin généré:\n{out_path}")

    def _delete_employee(self, employee_id: int):
        reply = QMessageBox.question(
            self, "Confirmation", "Supprimer cet employé ?", QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            try:
                self.employee_service.delete_employee(employee_id)
                self.refresh_data()
            except Exception as err:
                QMessageBox.critical(self, "Erreur", str(err))
