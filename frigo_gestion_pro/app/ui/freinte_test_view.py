from decimal import Decimal, InvalidOperation
from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QDoubleSpinBox,
    QFormLayout,
    QFrame,
    QGridLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from frigo_gestion_pro.app.business.freinte_calculator import FreinteCalculator
from frigo_gestion_pro.app.i18n.translator import get_translator
from frigo_gestion_pro.app.ui.widgets.header import PageHeader


class FreinteTestView(QWidget):
    """Interactive verification screen for freinte and net-weight calculations."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.translator = get_translator()
        self._build_ui()

    def _tr(self, text: str) -> str:
        return self.translator.translate_text(text)

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(PageHeader(
            title=self._tr("Test Freinte & Poids Net"),
            subtitle=self._tr("Vérification du poids brut, de la freinte et du poids net facturable"),
            buttons=[(self._tr("Réinitialiser"), "secondary", self._reset)],
        ))

        body = QFrame()
        body.setObjectName("cardContainer")
        layout = QVBoxLayout(body)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(16)

        self.help_label = QLabel(self._tr("Cette interface permet de vérifier la formule avant la facturation. La freinte reste optionnelle : 0 % signifie aucune déduction."))
        self.help_label.setWordWrap(True)
        self.help_label.setStyleSheet("color: #D7EDFF; font-size: 12px;")
        layout.addWidget(self.help_label)

        form = QFormLayout()
        form.setSpacing(12)
        self.gross = QDoubleSpinBox()
        self.gross.setRange(0, 100000000)
        self.gross.setDecimals(2)
        self.gross.setValue(1000.00)
        self.gross.setSuffix(" kg")
        self.rate = QDoubleSpinBox()
        self.rate.setRange(0, 100)
        self.rate.setDecimals(2)
        self.rate.setValue(2.00)
        self.rate.setSuffix(" %")
        self.enabled = QCheckBox(self._tr("Appliquer la Freinte"))
        self.enabled.setChecked(True)
        self.actual_exit = QDoubleSpinBox()
        self.actual_exit.setRange(0, 100000000)
        self.actual_exit.setDecimals(2)
        self.actual_exit.setValue(980.00)
        self.actual_exit.setSuffix(" kg")
        self.actual_exit.setSpecialValueText(self._tr("Non renseigné"))
        form.addRow(self._tr("Poids brut / total :"), self.gross)
        form.addRow(self._tr("Taux de Freinte :"), self.rate)
        form.addRow("", self.enabled)
        form.addRow(self._tr("Poids réel à la sortie (facultatif) :"), self.actual_exit)
        layout.addLayout(form)

        self.btn_check = QPushButton(self._tr("Vérifier le calcul"))
        self.btn_check.setObjectName("btnSuccess")
        self.btn_check.clicked.connect(self._calculate)
        layout.addWidget(self.btn_check, alignment=Qt.AlignLeft)

        self.result_frame = QFrame()
        self.result_frame.setObjectName("cardContainer")
        grid = QGridLayout(self.result_frame)
        grid.setHorizontalSpacing(24)
        grid.setVerticalSpacing(10)
        self.result_labels = {}
        for row, key in enumerate(("Poids brut", "Freinte calculée", "Poids net attendu", "Poids réel sortie", "Écart de contrôle", "Statut")):
            name = QLabel(self._tr(key + ":"))
            value = QLabel("—")
            value.setStyleSheet("font-size: 14px; font-weight: bold; color: #72E6FF;")
            grid.addWidget(name, row, 0)
            grid.addWidget(value, row, 1)
            self.result_labels[key] = value
        layout.addWidget(self.result_frame)
        layout.addStretch()
        root.addWidget(body)
        self._calculate()

    @staticmethod
    def _dec(value: float) -> Decimal:
        return Decimal(str(value)).quantize(Decimal("0.01"))

    def _calculate(self):
        gross = self._dec(self.gross.value())
        rate = self._dec(self.rate.value()) if self.enabled.isChecked() else Decimal("0.00")
        try:
            loss, net = FreinteCalculator.compute_net_and_freinte(gross, rate)
            actual = self._dec(self.actual_exit.value()) if self.actual_exit.value() > 0 else None
            variance = (actual - net).quantize(Decimal("0.01")) if actual is not None else None
            status = self._tr("CORRECT : le poids net correspond à la formule") if variance in (None, Decimal("0.00")) else self._tr("ALERTE : le poids réel ne correspond pas au poids net attendu")
            self.result_labels["Poids brut"].setText(f"{gross:.2f} kg")
            self.result_labels["Freinte calculée"].setText(f"{loss:.2f} kg ({rate:.2f} %)")
            self.result_labels["Poids net attendu"].setText(f"{net:.2f} kg")
            self.result_labels["Poids réel sortie"].setText(f"{actual:.2f} kg" if actual is not None else self._tr("Non renseigné"))
            self.result_labels["Écart de contrôle"].setText(f"{variance:+.2f} kg" if variance is not None else "—")
            self.result_labels["Statut"].setText(status)
            self.result_labels["Statut"].setStyleSheet("font-size: 14px; font-weight: bold; color: #34D399;" if variance in (None, Decimal("0.00")) else "font-size: 14px; font-weight: bold; color: #FCA5A5;")
        except (InvalidOperation, ValueError) as exc:
            self.result_labels["Statut"].setText(f"{self._tr('Erreur')}: {exc}")

    def _reset(self):
        self.gross.setValue(1000.00)
        self.rate.setValue(2.00)
        self.enabled.setChecked(True)
        self.actual_exit.setValue(980.00)
        self._calculate()
