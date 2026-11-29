"""
Dark navy and sky-cyan enterprise styling for Frigo Gestion Pro.
"""

MAIN_STYLESHEET = """
QWidget {
    font-family: 'Segoe UI', 'Noto Sans Arabic', sans-serif;
    font-size: 13px;
    color: #E7F4FF;
    background-color: #081B33;
}

QMainWindow {
    background-color: #081B33;
}

/* Navy navigation rail */
#sidebar {
    background-color: #061A33;
    border-right: 1px solid #183D63;
}

#sidebar QLabel#appTitle {
    color: #FFFFFF;
    font-size: 16px;
    font-weight: bold;
    padding: 16px 12px 4px 12px;
}

#sidebar QLabel#appSubtitle {
    color: #72C7D8;
    font-size: 11px;
    padding: 0px 12px 16px 12px;
}

#sidebar QPushButton {
    text-align: left;
    color: #D9EEFA;
    background-color: transparent;
    border: none;
    border-radius: 7px;
    padding: 10px 16px;
    margin: 2px 8px;
    font-size: 13px;
    font-weight: 600;
}

#sidebar QPushButton:hover {
    color: #FFFFFF;
    background-color: #12365A;
}

#sidebar QPushButton:checked, #sidebar QPushButton[active="true"] {
    color: #FFFFFF;
    background-color: #167FC1;
    font-weight: bold;
}

#topHeader {
    background-color: #0B2442;
    border-bottom: 1px solid #183D63;
    padding: 8px 16px;
}

#topHeader QLabel#pageTitle {
    font-size: 18px;
    font-weight: bold;
    color: #FFFFFF;
}

.CardWidget, #cardContainer {
    background-color: #0E2948;
    border: 1px solid #1E527A;
    border-radius: 10px;
    padding: 16px;
}

#kpiCard {
    background-color: #0E2948;
    border: 1px solid #1E527A;
    border-radius: 10px;
    padding: 16px;
}

#kpiCard QLabel#kpiValue {
    font-size: 22px;
    font-weight: bold;
    color: #62E0D0;
}

#kpiCard QLabel#kpiTitle {
    font-size: 12px;
    font-weight: 600;
    color: #A9D7E5;
}

QPushButton {
    background-color: #1597C8;
    color: #FFFFFF;
    border: 1px solid #3BC4E0;
    border-radius: 7px;
    padding: 8px 16px;
    font-size: 13px;
    font-weight: 600;
}

QPushButton:hover {
    background-color: #1CB4D0;
    border-color: #72E6E8;
}

QPushButton:pressed {
    background-color: #0F6F9D;
}

QPushButton:disabled {
    background-color: #244663;
    color: #A8C3D1;
    border-color: #315A77;
}

QPushButton#btnSecondary {
    background-color: #173A5B;
    color: #D9EEFA;
    border: 1px solid #36769A;
}

QPushButton#btnSecondary:hover {
    background-color: #235274;
    color: #FFFFFF;
}

QPushButton#btnSuccess {
    background-color: #079A88;
    color: #FFFFFF;
    border-color: #47D9BF;
}

QPushButton#btnSuccess:hover {
    background-color: #0BB79F;
}

QPushButton#btnDanger {
    background-color: #C94763;
    color: #FFFFFF;
    border-color: #F0788A;
}

QPushButton#btnDanger:hover {
    background-color: #E05A72;
}

QLineEdit, QComboBox, QDateEdit, QDateTimeEdit, QSpinBox, QDoubleSpinBox, QTextEdit {
    background-color: #102F50;
    border: 1px solid #347397;
    border-radius: 7px;
    padding: 6px 10px;
    font-size: 13px;
    color: #F2FAFF;
    selection-background-color: #167FC1;
    selection-color: #FFFFFF;
}

QLineEdit:focus, QComboBox:focus, QDateEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QTextEdit:focus {
    border: 2px solid #45D6E2;
    background-color: #12395D;
}

QLineEdit:disabled, QComboBox:disabled {
    background-color: #17324D;
    color: #9BB7C6;
}

QComboBox QAbstractItemView {
    background-color: #102F50;
    color: #F2FAFF;
    selection-background-color: #167FC1;
    selection-color: #FFFFFF;
    border: 1px solid #347397;
}

QTableWidget, QTableView {
    background-color: #0C2643;
    alternate-background-color: #102F50;
    color: #E7F4FF;
    border: 1px solid #1E527A;
    border-radius: 7px;
    gridline-color: #1A456A;
    selection-background-color: #155C8A;
    selection-color: #FFFFFF;
    font-size: 13px;
}

QHeaderView::section {
    background-color: #12395D;
    color: #B9F0F0;
    font-size: 12px;
    font-weight: bold;
    border: none;
    border-bottom: 2px solid #2DAFC7;
    padding: 8px 10px;
}

QTableWidget::item {
    padding: 6px 10px;
    border-bottom: 1px solid #173E60;
}

QScrollBar:vertical {
    border: none;
    background-color: #0A213B;
    width: 8px;
    margin: 0px;
    border-radius: 4px;
}

QScrollBar::handle:vertical {
    background-color: #2A7898;
    min-height: 20px;
    border-radius: 4px;
}

QScrollBar::handle:vertical:hover {
    background-color: #31C2D3;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}

QTabWidget::pane {
    border: 1px solid #1E527A;
    background-color: #0C2643;
    border-radius: 7px;
}

QTabBar::tab {
    background-color: #12395D;
    color: #A9D7E5;
    padding: 8px 16px;
    border-top-left-radius: 7px;
    border-top-right-radius: 7px;
    margin-right: 4px;
    font-weight: 600;
}

QTabBar::tab:selected {
    background-color: #167FC1;
    color: #FFFFFF;
    border-bottom: 2px solid #62E0D0;
}

QStatusBar {
    background-color: #061A33;
    color: #A9D7E5;
    border-top: 1px solid #183D63;
    font-size: 12px;
}
"""

GLOBAL_STYLESHEET = MAIN_STYLESHEET
