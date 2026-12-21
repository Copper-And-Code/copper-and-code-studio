# SPDX-License-Identifier: GPL-3.0-or-later
"""A line of text with its buttons over the pages, for what the person should know and may answer later."""
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QFrame, QGridLayout, QHBoxLayout, QLabel, QPushButton, QSizePolicy, QWidget


class NoticeBar(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("noticeBar")
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
        self.text = QLabel()
        self.text.setTextFormat(Qt.PlainText)  # it may hold the name of a file or an error
        self.text.setWordWrap(True)
        self._buttons = QWidget()
        self._row = QHBoxLayout(self._buttons)
        self._row.setContentsMargins(0, 0, 0, 0)
        self._row.addStretch(1)
        self._layout = QGridLayout(self)
        self._layout.setContentsMargins(8, 3, 6, 3)
        self._layout.setVerticalSpacing(3)
        self._layout.setColumnStretch(0, 1)
        self._two_rows = None
        self._calm = QTimer(self, singleShot=True, interval=1500, timeout=lambda: self._set_alert(False))
        self._arrange()
        self.hide()

    def add_button(self, text, activated):
        button = QPushButton(text)
        button.clicked.connect(lambda: activated())
        self._row.addWidget(button)
        return button

    def show_text(self, text):
        if text != self.text.text():
            self._set_alert(False)
        self.text.setText(text)
        self._arrange()
        self.setVisible(bool(text))

    def stand_out(self):
        """Draw the eye for a moment: here is why nothing happened."""
        self._set_alert(True)
        self._calm.start()

    def _set_alert(self, alert):
        if bool(self.property("alert")) != alert:
            self.setProperty("alert", alert)
            for widget in (self, self.text):  # the style looks at a property only when asked
                widget.style().unpolish(widget)
                widget.style().polish(widget)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._arrange()

    def _arrange(self):
        """One line where there is room; the buttons under the text where the pages are narrow."""
        margins = self._layout.contentsMargins()
        room = self.width() - margins.left() - margins.right() - self._layout.horizontalSpacing()
        needed = self.text.fontMetrics().horizontalAdvance(self.text.text()) + 4 + self._buttons.sizeHint().width()
        two_rows = needed > room
        if two_rows != self._two_rows:
            self._two_rows = two_rows
            self._layout.addWidget(self.text, 0, 0, 1, 2 if two_rows else 1)
            self._layout.addWidget(self._buttons, 1 if two_rows else 0, 0 if two_rows else 1, 1, 2 if two_rows else 1)
