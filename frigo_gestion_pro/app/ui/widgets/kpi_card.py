"""
Reusable KPI Summary Card Widget
"""
from typing import Optional
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout


class KPICard(QFrame):
    """Visual metric display card with title, numeric value, unit, and accent color."""

    def __init__(
        self,
        title: str,
        value: str = "0",
        unit: Optional[str] = None,
        accent_color: str = "#2563EB",
        parent=None,
    ):
        super().__init__(parent)
        self.setObjectName("kpiCard")
        self.setStyleSheet(f"""
            #kpiCard {{
                background-color: #0E2948;
                border: 1px solid #347397;
                border-left: 4px solid {accent_color};
                border-radius: 8px;
                padding: 12px;
            }}
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(4)

        self.lbl_title = QLabel(title)
        self.lbl_title.setObjectName("kpiTitle")
        self.lbl_title.setStyleSheet("font-size: 11pt; font-weight: 700; color: #B9D7EA; background: transparent; text-transform: uppercase;")
        layout.addWidget(self.lbl_title)

        val_layout = QHBoxLayout()
        val_layout.setSpacing(6)

        self.lbl_value = QLabel(value)
        self.lbl_value.setObjectName("kpiValue")
        self.lbl_value.setStyleSheet(f"font-size: 20pt; font-weight: 700; color: #62E0D0; background: transparent;")
        val_layout.addWidget(self.lbl_value)

        if unit:
            self.lbl_unit = QLabel(unit)
            self.lbl_unit.setStyleSheet("font-size: 12px; font-weight: 500; color: #94A3B8; padding-top: 4px;")
            val_layout.addWidget(self.lbl_unit)

        val_layout.addStretch()
        layout.addLayout(val_layout)

    def set_value(self, value: str):
        self.lbl_value.setText(value)

    def set_title(self, title: str):
        self.lbl_title.setText(title)
