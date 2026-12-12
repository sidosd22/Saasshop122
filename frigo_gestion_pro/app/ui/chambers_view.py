"""
Cold Chambers Management View
"""
from typing import Optional
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)
from frigo_gestion_pro.app.i18n.translator import get_translator
from frigo_gestion_pro.app.models.chamber import Chamber, ChamberStatus
from frigo_gestion_pro.app.services.chamber_service import ChamberService
from frigo_gestion_pro.app.ui.widgets.header import PageHeader
from frigo_gestion_pro.app.utils.helpers import format_weight


class ChamberDialog(QDialog):
    """Modal for creating/editing cold chamber configurations."""

    def __init__(self, chamber: Optional[Chamber] = None, parent=None):
        super().__init__(parent)
        self.chamber = chamber
        self.translator = get_translator()
        self.setWindowTitle(self.translator.translate_text("Fiche Chambre Froide / بيانات غرفة التبريد"))
        self.setFixedSize(400, 360)

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        form = QFormLayout()
        form.setSpacing(8)

        self.txt_code = QLineEdit()
        self.txt_code.setPlaceholderText(self.translator.translate_text("ex: CH-01"))
        form.addRow(QLabel(self.translator.translate_text("Code / Identifiant *:")), self.txt_code)

        self.txt_name = QLineEdit()
        self.txt_name.setPlaceholderText(self.translator.translate_text("ex: Chambre Pommes / Poires"))
        form.addRow(QLabel(self.translator.translate_text("Désignation *:")), self.txt_name)

        self.spin_capacity = QDoubleSpinBox()
        self.spin_capacity.setRange(100, 5000000)
        self.spin_capacity.setDecimals(1)
        self.spin_capacity.setSuffix(" kg")
        self.spin_capacity.setValue(50000)
        form.addRow(QLabel(self.translator.translate_text("Capacité Maximale *:")), self.spin_capacity)

        self.spin_boxes = QSpinBox()
        self.spin_boxes.setRange(0, 100000)
        self.spin_boxes.setValue(2500)
        form.addRow(QLabel(self.translator.translate_text("Capacité Caisses:")), self.spin_boxes)

        self.spin_temp_min = QDoubleSpinBox()
        self.spin_temp_min.setRange(-30.0, 30.0)
        self.spin_temp_min.setDecimals(1)
        self.spin_temp_min.setSuffix(" °C")
        self.spin_temp_min.setValue(0.0)
        form.addRow(QLabel(self.translator.translate_text("Température Min:")), self.spin_temp_min)

        self.spin_temp_max = QDoubleSpinBox()
        self.spin_temp_max.setRange(-30.0, 30.0)
        self.spin_temp_max.setDecimals(1)
        self.spin_temp_max.setSuffix(" °C")
        self.spin_temp_max.setValue(4.0)
        form.addRow(QLabel(self.translator.translate_text("Température Max:")), self.spin_temp_max)

        self.cb_status = QComboBox()
        self.cb_status.addItems([s.value for s in ChamberStatus])
        form.addRow(QLabel(self.translator.translate_text("Statut Opérationnel:")), self.cb_status)

        layout.addLayout(form)

        if chamber:
            def _field(key, default=""):
                if isinstance(chamber, dict):
                    return chamber.get(key, default)
                return getattr(chamber, key, default)

            self.txt_code.setText(str(_field("code", _field("chamber_code", ""))))
            self.txt_code.setEnabled(False)  # Immutable code
            self.txt_name.setText(str(_field("name", _field("chamber_name", ""))))
            self.spin_capacity.setValue(float(_field("capacity_kg", _field("capacity_tonnes", 0.0) * 1000.0)))
            self.spin_boxes.setValue(int(_field("capacity_boxes", 0) or 0))
            self.spin_temp_min.setValue(float(_field("temp_min_c", _field("temperature_min", 0.0))))
            self.spin_temp_max.setValue(float(_field("temp_max_c", _field("temperature_max", 4.0))))
            self.cb_status.setCurrentText(str(_field("status", ChamberStatus.AVAILABLE.value)))

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        btn_cancel = QPushButton(self.translator.translate_text("Annuler"))
        btn_cancel.setObjectName("btnSecondary")
        btn_cancel.clicked.connect(self.reject)

        btn_save = QPushButton(self.translator.translate_text("Enregistrer"))
        btn_save.setObjectName("btnSuccess")
        btn_save.clicked.connect(self._validate)

        btn_layout.addWidget(btn_cancel)
        btn_layout.addWidget(btn_save)
        layout.addLayout(btn_layout)

    def _validate(self):
        if not self.txt_code.text().strip() or not self.txt_name.text().strip():
            QMessageBox.warning(self, self.translator.translate_text("Validation"), self.translator.translate_text("Code et désignation obligatoires."))
            return
        self.accept()

    def get_data(self):
        return {
            "code": self.txt_code.text().strip().upper(),
            "name": self.txt_name.text().strip(),
            "capacity_kg": self.spin_capacity.value(),
            "capacity_boxes": self.spin_boxes.value(),
            "temp_min_c": self.spin_temp_min.value(),
            "temp_max_c": self.spin_temp_max.value(),
            "status": self.cb_status.currentText(),
        }


class ChambersView(QWidget):
    """Chambers Registry & Capacity Monitoring View."""

    def __init__(self, chamber_service: ChamberService, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.chamber_service = chamber_service
        self.translator = get_translator()

        self._setup_ui()
        self.refresh_data()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Header
        self.header = PageHeader(
            title=self.translator.get("menu_chambers"),
            subtitle=self.translator.translate_text("Suivi technique des chambres froides, gestion des capacités et températures"),
            buttons=[
                (self.translator.translate_text("Actualiser"), "secondary", self.refresh_data),
                (self.translator.translate_text("+ Nouvelle Chambre / غرفة جديدة"), "success", self._open_add_dialog),
            ],
        )
        layout.addWidget(self.header)

        # Content Card
        card = QFrame()
        card.setObjectName("cardContainer")
        c_layout = QVBoxLayout(card)
        c_layout.setContentsMargins(20, 16, 20, 16)
        c_layout.setSpacing(12)

        self.table = QTableWidget()
        self.table.setColumnCount(8)
        self.table.setHorizontalHeaderLabels([
            self.translator.translate_text("Code"),
            self.translator.translate_text("Désignation"),
            self.translator.translate_text("Capacité (kg)"),
            "Stock Actuel (kg)",
            "Taux d'Occupation",
            self.translator.translate_text("Plage Température"),
            self.translator.translate_text("Statut"),
            self.translator.translate_text("Actions"),
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(7, QHeaderView.ResizeToContents)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        c_layout.addWidget(self.table)

        layout.addWidget(card)

    def refresh_data(self):
        occupancy_data = self.chamber_service.get_chamber_occupancy_report()
        self.table.setRowCount(len(occupancy_data))

        for row, ch in enumerate(occupancy_data):
            self.table.setItem(row, 0, QTableWidgetItem(ch["code"]))
            self.table.setItem(row, 1, QTableWidgetItem(ch["name"]))
            self.table.setItem(row, 2, QTableWidgetItem(format_weight(ch["capacity_kg"])))
            self.table.setItem(row, 3, QTableWidgetItem(format_weight(ch["current_weight_kg"])))

            # Progress Bar for occupancy
            bar = QProgressBar()
            pct = int(min(100, max(0, ch.get("occupancy_rate_percentage", 0.0))))
            bar.setValue(pct)
            bar.setFormat(f"{pct} %")
            bar.setAlignment(Qt.AlignCenter)
            if pct >= 90:
                bar.setStyleSheet("QProgressBar::chunk { background-color: #DC2626; }")
            elif pct >= 70:
                bar.setStyleSheet("QProgressBar::chunk { background-color: #D97706; }")
            else:
                bar.setStyleSheet("QProgressBar::chunk { background-color: #059669; }")
            self.table.setCellWidget(row, 4, bar)

            temp_range = f"{ch.get('temp_min_c', 0.0):.1f}°C à {ch.get('temp_max_c', 0.0):.1f}°C"
            self.table.setItem(row, 5, QTableWidgetItem(temp_range))

            st_item = QTableWidgetItem(ch["status"])
            self.table.setItem(row, 6, st_item)

            # Actions
            act_w = QWidget()
            act_l = QHBoxLayout(act_w)
            act_l.setContentsMargins(4, 2, 4, 2)
            act_l.setSpacing(4)

            btn_edit = QPushButton(self.translator.translate_text("Modifier"))
            btn_edit.setObjectName("btnSecondary")
            btn_edit.clicked.connect(lambda _, c_id=ch["id"]: self._open_edit_dialog(c_id))

            btn_del = QPushButton(self.translator.translate_text("Supprimer"))
            btn_del.setObjectName("btnDanger")
            btn_del.clicked.connect(lambda _, c_id=ch["id"]: self._delete_chamber(c_id))

            act_l.addWidget(btn_edit)
            act_l.addWidget(btn_del)
            self.table.setCellWidget(row, 7, act_w)

    def _open_add_dialog(self):
        dlg = ChamberDialog(parent=self)
        if dlg.exec() == QDialog.Accepted:
            data = dlg.get_data()
            try:
                self.chamber_service.create_chamber(
                    code=data["code"],
                    name=data["name"],
                    capacity_kg=data["capacity_kg"],
                    capacity_boxes=data["capacity_boxes"],
                    temp_min_c=data["temp_min_c"],
                    temp_max_c=data["temp_max_c"],
                )
                self.refresh_data()
            except Exception as err:
                QMessageBox.critical(self, "Erreur", str(err))

    def _open_edit_dialog(self, chamber_id: int):
        chamber = self.chamber_service.get_chamber_by_id(chamber_id)
        if not chamber:
            return
        dlg = ChamberDialog(chamber=chamber, parent=self)
        if dlg.exec() == QDialog.Accepted:
            data = dlg.get_data()
            try:
                self.chamber_service.update_chamber(
                    chamber_id=chamber_id,
                    name=data["name"],
                    capacity_kg=data["capacity_kg"],
                    capacity_boxes=data["capacity_boxes"],
                    temp_min_c=data["temp_min_c"],
                    temp_max_c=data["temp_max_c"],
                    status=data["status"],
                )
                self.refresh_data()
            except Exception as err:
                QMessageBox.critical(self, "Erreur", str(err))

    def _delete_chamber(self, chamber_id: int):
        reply = QMessageBox.question(
            self, "Confirmation", "Supprimer cette chambre froide ?", QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            try:
                self.chamber_service.delete_chamber(chamber_id)
                self.refresh_data()
            except Exception as err:
                QMessageBox.critical(self, "Erreur", str(err))
