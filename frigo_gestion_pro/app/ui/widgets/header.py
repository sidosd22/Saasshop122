"""
Page Header Bar Widget
"""
from typing import List, Optional, Tuple
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout


class PageHeader(QFrame):
    """Standardized page header with title, descriptive subtitle, and action buttons."""

    def __init__(
        self,
        title: str,
        subtitle: Optional[str] = None,
        buttons: Optional[List[Tuple[str, str, callable]]] = None,  # (label, variant, slot)
        parent=None,
    ):
        super().__init__(parent)
        self.setObjectName("topHeader")
        self.setMinimumHeight(86)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(24, 16, 24, 16)
        layout.setSpacing(18)

        text_layout = QVBoxLayout()
        text_layout.setSpacing(6)

        self.lbl_title = QLabel(title)
        self.lbl_title.setObjectName("pageTitle")
        self.lbl_title.setStyleSheet("font-size: 18pt; font-weight: 700; color: #EAF6FF; background: transparent;")
        self.lbl_title.setMinimumHeight(28)
        self.lbl_title.setWordWrap(True)
        text_layout.addWidget(self.lbl_title)

        if subtitle:
            self.lbl_sub = QLabel(subtitle)
            self.lbl_sub.setStyleSheet("font-size: 11pt; font-weight: 500; color: #B9D7EA; background: transparent;")
            self.lbl_sub.setWordWrap(True)
            self.lbl_sub.setMinimumHeight(24)
            text_layout.addWidget(self.lbl_sub)

        layout.addLayout(text_layout)
        layout.addStretch()

        if buttons:
            btn_layout = QHBoxLayout()
            btn_layout.setSpacing(8)
            for label, variant, slot in buttons:
                btn = QPushButton(label)
                if variant == "success":
                    btn.setObjectName("btnSuccess")
                elif variant == "secondary":
                    btn.setObjectName("btnSecondary")
                elif variant == "danger":
                    btn.setObjectName("btnDanger")
                btn.clicked.connect(slot)
                btn_layout.addWidget(btn)
            layout.addLayout(btn_layout)

    def set_title(self, title: str):
        self.lbl_title.setText(title)
