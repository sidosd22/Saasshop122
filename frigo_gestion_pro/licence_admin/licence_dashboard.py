"""
Vendor dashboard: one signed licence per customer machine.

Run it on the vendor's own computer, from the frigo_gestion_pro folder:
    python licence_admin/licence_dashboard.py

This is a developer tool. It is not part of the customer application and is never
part of the dist folder or of a customer ZIP.
"""

import sys
from pathlib import Path

PROJECT_PARENT = Path(__file__).resolve().parents[2]
if str(PROJECT_PARENT) not in sys.path:
    sys.path.insert(0, str(PROJECT_PARENT))

from PySide6.QtCore import QDate
from PySide6.QtGui import QFont, QGuiApplication
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QCheckBox,
    QComboBox,
    QDateEdit,
    QDialog,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from frigo_gestion_pro.licence_admin import licence_issuer as core

TABLE_COLUMNS = [
    ("issued_at_utc", "Émise (UTC)"),
    ("company_name", "Société"),
    ("customer_name", "Client"),
    ("machine_id", "Machine"),
    ("edition", "Édition"),
    ("expires_on", "Expire le"),
    ("max_chambers", "Chambres"),
    ("license_id", "N° licence"),
]
CREATE_CONFIRMATION = "CREER"


class VerifyDialog(QDialog):
    """Checks a licence text against a machine ID, the same way the application does."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Vérifier une licence")
        self.resize(640, 420)
        self.machine_edit = QLineEdit()
        self.machine_edit.setPlaceholderText("FGP-XXXX-XXXX-XXXX-XXXX")
        self.machine_edit.setMaxLength(23)
        self.licence_edit = QPlainTextEdit()
        self.licence_edit.setPlaceholderText("Collez ici la clé de licence")
        self.result_label = QLabel()
        self.result_label.setWordWrap(True)
        check = QPushButton("Vérifier")
        check.clicked.connect(self._check)
        form = QFormLayout()
        form.addRow("Identifiant machine", self.machine_edit)
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(self.licence_edit, 1)
        layout.addWidget(check)
        layout.addWidget(self.result_label)

    def _check(self) -> None:
        self.result_label.setText(core.check_licence(self.licence_edit.toPlainText(), self.machine_edit.text()))


class LicenceDashboard(QMainWindow):
    """Main window: the key, the new licence, the key to send, and the history of licences."""

    def __init__(self, home: Path | None = None):
        super().__init__()
        self.home = Path(home) if home is not None else core.default_home()
        self.home.mkdir(parents=True, exist_ok=True)
        self.history_path = self.home / "licences_emises.json"
        self.private_raw: str | None = None
        self.records: list[dict] = []
        self.setWindowTitle("Frigo Gestion Pro — Émission des licences")
        self.resize(1200, 780)
        self._build()
        self._restore_key()
        self._reload_history()

    # --- Layout ---------------------------------------------------------------

    def _build(self) -> None:
        root = QWidget()
        layout = QVBoxLayout(root)
        layout.addWidget(self._key_box())
        middle = QHBoxLayout()
        middle.addWidget(self._form_box(), 3)
        middle.addWidget(self._output_box(), 2)
        layout.addLayout(middle)
        layout.addWidget(self._history_box(), 1)
        self.setCentralWidget(root)

    def _key_box(self) -> QGroupBox:
        box = QGroupBox("1. Clé privée du vendeur")
        row = QHBoxLayout(box)
        self.key_status = QLabel()
        self.key_status.setWordWrap(True)
        choose = QPushButton("Choisir le fichier de clé…")
        choose.clicked.connect(self._choose_key)
        create = QPushButton("Créer une nouvelle clé…")
        create.clicked.connect(self._create_key)
        row.addWidget(self.key_status, 1)
        row.addWidget(choose)
        row.addWidget(create)
        return box

    def _form_box(self) -> QGroupBox:
        box = QGroupBox("2. Nouvelle licence")
        form = QFormLayout(box)
        self.customer_edit = QLineEdit()
        self.customer_edit.setPlaceholderText("Nom et prénom du contact")
        self.company_edit = QLineEdit()
        self.company_edit.setPlaceholderText("Nom de la société")
        self.machine_edit = QLineEdit()
        self.machine_edit.setPlaceholderText("FGP-XXXX-XXXX-XXXX-XXXX, copié depuis l'écran d'activation")
        self.machine_edit.setMaxLength(23)
        self.edition_combo = QComboBox()
        self.edition_combo.setEditable(True)
        self.edition_combo.addItems(["ENTERPRISE", "COMMERCIAL", "STANDARD"])
        self.expiry_edit = QDateEdit(QDate(2099, 12, 31))
        self.expiry_edit.setCalendarPopup(True)
        self.expiry_edit.setDisplayFormat("yyyy-MM-dd")
        self.expiry_edit.setMinimumDate(QDate.currentDate())
        self.chambers_spin = QSpinBox()
        self.chambers_spin.setRange(1, 999)
        self.chambers_spin.setValue(core.DEFAULT_MAX_CHAMBERS)
        modules = QWidget()
        modules_row = QHBoxLayout(modules)
        modules_row.setContentsMargins(0, 0, 0, 0)
        self.feature_checks: list[QCheckBox] = []
        for name in core.DEFAULT_FEATURES:
            check = QCheckBox(name)
            check.setChecked(True)
            modules_row.addWidget(check)
            self.feature_checks.append(check)
        form.addRow("Nom du contact", self.customer_edit)
        form.addRow("Société", self.company_edit)
        form.addRow("Identifiant machine", self.machine_edit)
        form.addRow("Édition", self.edition_combo)
        form.addRow("Expire le", self.expiry_edit)
        form.addRow("Chambres max", self.chambers_spin)
        form.addRow("Modules", modules)
        generate = QPushButton("Générer la licence")
        generate.setDefault(True)
        generate.clicked.connect(self._generate)
        form.addRow(generate)
        return box

    def _output_box(self) -> QGroupBox:
        box = QGroupBox("3. Clé à envoyer au client")
        layout = QVBoxLayout(box)
        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)
        self.output.setPlaceholderText(
            "La clé apparaîtra ici après génération. Le client la colle dans l'écran d'activation."
        )
        mono = QFont("Consolas")
        mono.setStyleHint(QFont.StyleHint.Monospace)
        self.output.setFont(mono)
        copy = QPushButton("Copier la clé")
        copy.clicked.connect(self._copy_output)
        save = QPushButton("Enregistrer dans un fichier…")
        save.clicked.connect(self._save_output)
        buttons = QHBoxLayout()
        buttons.addWidget(copy)
        buttons.addWidget(save)
        layout.addWidget(self.output, 1)
        layout.addLayout(buttons)
        return box

    def _history_box(self) -> QGroupBox:
        box = QGroupBox("4. Licences déjà émises")
        layout = QVBoxLayout(box)
        bar = QHBoxLayout()
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Rechercher par société, client, machine…")
        self.search_edit.textChanged.connect(self._filter_table)
        verify = QPushButton("Vérifier une licence…")
        verify.clicked.connect(self._verify_licence)
        copy_row = QPushButton("Copier la clé de la ligne")
        copy_row.clicked.connect(self._copy_selected_key)
        export = QPushButton("Exporter en CSV…")
        export.clicked.connect(self._export_csv)
        for widget in (self.search_edit, verify, copy_row, export):
            bar.addWidget(widget)
        self.table = QTableWidget(0, len(TABLE_COLUMNS))
        self.table.setHorizontalHeaderLabels([label for _key, label in TABLE_COLUMNS])
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.horizontalHeader().setStretchLastSection(True)
        layout.addLayout(bar)
        layout.addWidget(self.table)
        return box

    # --- Private key ----------------------------------------------------------

    def _restore_key(self) -> None:
        path = core.read_key_path(self.home)
        if path is None:
            self._show_key_status()
            return
        try:
            self._use_key(core.load_private_key(path), path)
        except core.LicenceAdminError as err:
            self._show_key_status(path=path, error=str(err))

    def _use_key(self, private_raw: str, path: Path) -> None:
        self.private_raw = private_raw
        core.write_key_path(self.home, path)
        self._show_key_status(path=path)

    def _show_key_status(self, path: Path | None = None, error: str | None = None) -> None:
        if error:
            self.private_raw = None
            html = f'<b style="color:#b42318">Clé illisible : {error}</b>'
        elif self.private_raw is None:
            html = '<b style="color:#b42318">Aucune clé chargée : aucune licence ne peut être signée.</b>'
        elif core.matches_application(self.private_raw):
            html = '<b style="color:#067647">Clé chargée et compatible avec l\'application.</b>'
        else:
            html = (
                '<b style="color:#b42318">Clé chargée mais NON compatible avec l\'application : '
                "les licences seraient refusées. Choisissez le bon fichier de clé.</b>"
            )
        if path is not None:
            html += f'<br><span style="color:#667085">{path}</span>'
        self.key_status.setText(html)

    def _choose_key(self) -> None:
        filename, _ = QFileDialog.getOpenFileName(
            self,
            "Choisir le fichier de clé privée",
            str(self.home),
            "Fichier de clé (*.txt *.pem);;Tous les fichiers (*)",
        )
        if not filename:
            return
        try:
            self._use_key(core.load_private_key(Path(filename)), Path(filename))
        except core.LicenceAdminError as err:
            QMessageBox.warning(self, "Clé refusée", str(err))

    def _create_key(self) -> None:
        warning = (
            "Une nouvelle clé remplace celle utilisée jusqu'ici pour signer les licences.\n\n"
            "Les licences déjà envoyées restent signées avec l'ancienne clé. Il faudra recompiler "
            "l'application avec la nouvelle clé publique, et les anciennes licences ne marcheront "
            "plus avec cette nouvelle version.\n\n"
            "Ne le faites que si vous avez perdu l'ancienne clé. Tapez CREER pour continuer."
        )
        answer, ok = QInputDialog.getText(self, "Nouvelle clé privée", warning)
        if not ok or answer.strip().upper() != CREATE_CONFIRMATION:
            return
        filename, _ = QFileDialog.getSaveFileName(
            self,
            "Enregistrer la nouvelle clé privée",
            str(self.home / "cle_privee_vendeur_nouvelle.txt"),
            "Fichier de clé (*.txt)",
        )
        if not filename:
            return
        try:
            private_raw, raw_public, der_public = core.create_key_pair(Path(filename))
        except core.LicenceAdminError as err:
            QMessageBox.warning(self, "Clé non créée", str(err))
            return
        self._use_key(private_raw, Path(filename))
        QMessageBox.information(
            self,
            "Clé créée",
            "Remplacez ces deux lignes dans app/licensing/crypto.py, puis recompilez l'application :\n\n"
            f'VENDOR_PUBLIC_KEY_B64 = "{der_public}"\n'
            f'VENDOR_PUBLIC_KEY_RAW_B64 = "{raw_public}"\n\n'
            "Gardez le fichier de clé privée hors du projet et hors de toute livraison.",
        )

    # --- Licences -------------------------------------------------------------

    def _request_from_form(self) -> core.LicenceRequest:
        return core.LicenceRequest(
            customer_name=self.customer_edit.text(),
            company_name=self.company_edit.text(),
            machine_id=self.machine_edit.text(),
            edition=self.edition_combo.currentText(),
            expires_on=self.expiry_edit.date().toString("yyyy-MM-dd"),
            max_chambers=self.chambers_spin.value(),
            features=[check.text() for check in self.feature_checks if check.isChecked()],
        )

    def _generate(self) -> None:
        if self.private_raw is None:
            QMessageBox.warning(self, "Clé manquante", "Chargez d'abord la clé privée du vendeur (étape 1).")
            return
        if not core.matches_application(self.private_raw):
            QMessageBox.warning(
                self,
                "Clé incompatible",
                "Cette clé ne correspond pas à l'application. Une licence signée avec elle serait "
                "refusée par les clients.\n\nChoisissez le bon fichier de clé.",
            )
            return
        try:
            request = self._request_from_form().checked()
        except core.LicenceAdminError as err:
            QMessageBox.warning(self, "Information manquante", str(err))
            return
        previous = core.find_licences_for_machine(self.records, request.machine_id)
        if previous:
            last = previous[-1]
            answer = QMessageBox.question(
                self,
                "Machine déjà licenciée",
                f"Cette machine a déjà une licence émise le {last.get('issued_at_utc')} "
                f"pour {last.get('company_name')}.\n\nEn émettre une nouvelle quand même ?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if answer != QMessageBox.StandardButton.Yes:
                return
        try:
            issued = core.issue_licence(self.private_raw, request)
        except core.LicenceAdminError as err:
            QMessageBox.warning(self, "Licence non créée", str(err))
            return
        self.output.setPlainText(issued.licence_key)
        try:
            core.append_history(self.history_path, issued.record)
        except core.LicenceAdminError as err:
            QMessageBox.warning(
                self,
                "Historique non enregistré",
                f"La licence est créée (à droite) mais n'a pas été ajoutée à l'historique : {err}\n\n"
                "Copiez-la et enregistrez-la maintenant.",
            )
        self._reload_history()

    def _copy_output(self) -> None:
        text = self.output.toPlainText().strip()
        if text:
            QGuiApplication.clipboard().setText(text)
            self.statusBar().showMessage("Clé copiée dans le presse-papiers.", 5000)

    def _save_output(self) -> None:
        text = self.output.toPlainText().strip()
        if not text:
            return
        filename, _ = QFileDialog.getSaveFileName(
            self, "Enregistrer la licence", str(self.home / "licence_client.txt"), "Texte (*.txt)"
        )
        if not filename:
            return
        try:
            Path(filename).write_text(text + "\n", encoding="utf-8")
        except OSError as err:
            QMessageBox.warning(self, "Enregistrement impossible", str(err))
            return
        self.statusBar().showMessage(f"Licence enregistrée : {filename}", 6000)

    def _reload_history(self) -> None:
        try:
            self.records = core.load_history(self.history_path)
        except core.LicenceAdminError as err:
            self.records = []
            QMessageBox.warning(self, "Historique illisible", str(err))
        self.table.setRowCount(len(self.records))
        for row, record in enumerate(self.records):
            for column, (key, _label) in enumerate(TABLE_COLUMNS):
                self.table.setItem(row, column, QTableWidgetItem(str(record.get(key, ""))))
        self.table.resizeColumnsToContents()
        self._filter_table()

    def _filter_table(self) -> None:
        needle = self.search_edit.text().strip().lower()
        for row in range(self.table.rowCount()):
            text = " ".join(self.table.item(row, column).text() for column in range(self.table.columnCount()))
            self.table.setRowHidden(row, bool(needle) and needle not in text.lower())

    def _copy_selected_key(self) -> None:
        row = self.table.currentRow()
        if not 0 <= row < len(self.records):
            QMessageBox.information(self, "Aucune ligne", "Sélectionnez d'abord une licence dans le tableau.")
            return
        QGuiApplication.clipboard().setText(str(self.records[row].get("licence_key", "")))
        self.statusBar().showMessage("Clé de la ligne copiée.", 5000)

    def _export_csv(self) -> None:
        if not self.records:
            QMessageBox.information(self, "Rien à exporter", "Aucune licence n'a encore été émise.")
            return
        filename, _ = QFileDialog.getSaveFileName(
            self, "Exporter les licences", str(self.home / "licences_emises.csv"), "CSV (*.csv)"
        )
        if not filename:
            return
        try:
            core.export_csv(Path(filename), self.records)
        except OSError as err:
            QMessageBox.warning(self, "Export impossible", str(err))
            return
        self.statusBar().showMessage(f"Exporté : {filename}", 6000)

    def _verify_licence(self) -> None:
        VerifyDialog(self).exec()


def main() -> int:
    app = QApplication.instance() or QApplication(sys.argv)
    window = LicenceDashboard()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
