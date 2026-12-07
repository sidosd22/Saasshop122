"""
Cold Chain Temperature & Humidity Monitoring View
"""
from datetime import datetime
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
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)
from frigo_gestion_pro.app.i18n.translator import get_translator
from frigo_gestion_pro.app.services.chamber_service import ChamberService
from frigo_gestion_pro.app.services.temperature_service import TemperatureService
from frigo_gestion_pro.app.ui.widgets.header import PageHeader


class TemperatureRecordDialog(QDialog):
    """Dialog for manual or automated temperature readings logging."""

    def __init__(self, chamber_service: ChamberService, parent=None):
        super().__init__(parent)
        self.translator = get_translator()
        self.chamber_service = chamber_service
        self.setWindowTitle(self.translator.translate_text("Relevé de Température / تسجيل درجة الحرارة"))
        self.setFixedSize(380, 280)

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        form = QFormLayout()
        form.setSpacing(8)

        self.cb_chamb = QComboBox()
        for ch in self.chamber_service.get_all_chambers():
            self.cb_chamb.addItem(f"{ch.code} ({ch.name})", ch.id)
        form.addRow(self.translator.translate_text("Chambre Froide *:"), self.cb_chamb)

        self.sp_temp = QDoubleSpinBox()
        self.sp_temp.setRange(-30.0, 40.0)
        self.sp_temp.setDecimals(1)
        self.sp_temp.setSuffix(" °C")
        self.sp_temp.setValue(2.0)
        form.addRow(self.translator.translate_text("Température Mesurée *:"), self.sp_temp)

        self.sp_hum = QDoubleSpinBox()
        self.sp_hum.setRange(0.0, 100.0)
        self.sp_hum.setDecimals(1)
        self.sp_hum.setSuffix(" %")
        self.sp_hum.setValue(85.0)
        form.addRow(self.translator.translate_text("Hygrométrie (%):"), self.sp_hum)

        self.txt_notes = QLineEdit()
        self.txt_notes.setPlaceholderText(self.translator.translate_text("Remarques éventuelles..."))
        form.addRow(self.translator.translate_text("Notes:"), self.txt_notes)

        layout.addLayout(form)

        b_layout = QHBoxLayout()
        b_layout.addStretch()

        btn_cancel = QPushButton(self.translator.translate_text("Annuler"))
        btn_cancel.setObjectName("btnSecondary")
        btn_cancel.clicked.connect(self.reject)

        btn_save = QPushButton(self.translator.translate_text("Enregistrer Relevé"))
        btn_save.setObjectName("btnSuccess")
        btn_save.clicked.connect(self.accept)

        b_layout.addWidget(btn_cancel)
        b_layout.addWidget(btn_save)
        layout.addLayout(b_layout)

    def get_data(self):
        return {
            "chamber_id": self.cb_chamb.currentData(),
            "temp_c": self.sp_temp.value(),
            "humidity": self.sp_hum.value(),
            "notes": self.txt_notes.text().strip(),
        }


class TemperaturesView(QWidget):
    """Cold Chain Quality Assurance & Temperature Log View."""

    def __init__(
        self,
        temperature_service: TemperatureService,
        chamber_service: ChamberService,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self.temperature_service = temperature_service
        self.chamber_service = chamber_service
        self.translator = get_translator()

        self._setup_ui()
        self.refresh_data()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.header = PageHeader(
            title=self.translator.get("menu_temperatures"),
            subtitle="Traçabilité de la chaîne du froid, surveillance thermique continue et alertes",
            buttons=[
                ("Actualiser", "secondary", self.refresh_data),
                ("+ Nouveau Relevé / تسجيل قياس", "success", self._open_add_dialog),
            ],
        )
        layout.addWidget(self.header)

        card = QFrame()
        card.setObjectName("cardContainer")
        c_layout = QVBoxLayout(card)
        c_layout.setContentsMargins(20, 16, 20, 16)
        c_layout.setSpacing(12)

        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels([
            "Horodatage",
            self.translator.translate_text("Chambre"),
            self.translator.translate_text("Température (°C)"),
            self.translator.translate_text("Hygrométrie (%)"),
            self.translator.translate_text("Opérateur"),
            "Remarques / Alertes",
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        c_layout.addWidget(self.table)

        layout.addWidget(card)

    def refresh_data(self):
        logs = self.temperature_service.get_recent_logs(limit=100)
        self.table.setRowCount(len(logs))

        for row, lg in enumerate(logs):
            time_str = lg.timestamp.strftime("%Y-%m-%d %H:%M:%S") if isinstance(lg.timestamp, datetime) else str(lg.timestamp)
            self.table.setItem(row, 0, QTableWidgetItem(time_str))
            self.table.setItem(row, 1, QTableWidgetItem(lg.chamber.code))

            t_item = QTableWidgetItem(f"{float(lg.temperature):.1f} °C")
            # Color badge
            if lg.temperature < lg.chamber.temperature_min or lg.temperature > lg.chamber.temperature_max:
                t_item.setForeground(Qt.red)
            else:
                t_item.setForeground(Qt.darkGreen)
            self.table.setItem(row, 2, t_item)

            h_str = f"{float(lg.humidity):.1f} %" if lg.humidity is not None else "-"
            self.table.setItem(row, 3, QTableWidgetItem(h_str))
            self.table.setItem(row, 4, QTableWidgetItem(lg.recorded_by or "SYSTEM"))
            self.table.setItem(row, 5, QTableWidgetItem(lg.notes or "-"))

    def _open_add_dialog(self):
        dlg = TemperatureRecordDialog(chamber_service=self.chamber_service, parent=self)
        if dlg.exec() == QDialog.Accepted:
            data = dlg.get_data()
            try:
                self.temperature_service.record_temperature(
                    chamber_id=data["chamber_id"],
                    temperature_c=data["temp_c"],
                    humidity_percentage=data["humidity"],
                    notes=data["notes"],
                )
                self.refresh_data()
            except Exception as err:
                QMessageBox.critical(self, "Erreur", str(err))
