"""Shared high-contrast styling for progress and utility dialogs."""

BURN_DIALOG_STYLESHEET = """
    QDialog, QWidget {
        background-color: #20242b;
        color: #e8eaf0;
        font-size: 10pt;
    }
    QLabel {
        color: #e8eaf0;
        background: transparent;
    }
    QAbstractScrollArea, QAbstractScrollArea::viewport {
        background-color: #15191f;
        color: #f4f6fb;
    }
    QListWidget, QTextEdit {
        background-color: #15191f;
        color: #f4f6fb;
        border: 1px solid #4b5563;
        selection-background-color: #34577d;
        selection-color: #ffffff;
        padding: 5px;
    }
    QListWidget::viewport, QTextEdit::viewport {
        background-color: #15191f;
        color: #f4f6fb;
    }
    QListWidget::item {
        background-color: #15191f;
        color: #f4f6fb;
        padding: 3px;
    }
    QListWidget::item:selected {
        background-color: #34577d;
        color: #ffffff;
    }
    QProgressBar {
        background-color: #15191f;
        color: #f4f6fb;
        border: 1px solid #4b5563;
        border-radius: 4px;
        min-height: 18px;
        text-align: center;
    }
    QProgressBar::chunk {
        background-color: #34577d;
        border-radius: 3px;
    }
    QPushButton {
        background-color: #344256;
        color: #f4f6fb;
        border: 1px solid #53657d;
        border-radius: 5px;
        padding: 7px 11px;
    }
    QPushButton:hover { background-color: #40536c; }
    QPushButton:pressed { background-color: #26384c; }
    QPushButton:disabled {
        color: #858d99;
        background-color: #292f38;
    }
    QScrollBar:vertical {
        background-color: #20242b;
        width: 12px;
        margin: 0;
    }
    QScrollBar::handle:vertical {
        background-color: #536174;
        min-height: 24px;
        border-radius: 5px;
    }
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
        height: 0;
    }
    QToolTip {
        background-color: #303946;
        color: #ffffff;
        border: 1px solid #718096;
    }
"""


CONTEXT_MENU_STYLESHEET = """
    QMenu {
        background-color: #20242b;
        color: #f4f6fb;
        border: 1px solid #536174;
        padding: 4px;
    }
    QMenu::item {
        background-color: #20242b;
        color: #f4f6fb;
        padding: 6px 28px 6px 8px;
        min-height: 20px;
    }
    QMenu::item:selected {
        background-color: #34577d;
        color: #ffffff;
    }
    QMenu::item:disabled {
        background-color: #20242b;
        color: #858d99;
    }
    QMenu::separator {
        height: 1px;
        background-color: #46515f;
        margin: 4px 6px;
    }
"""


SEGMENT_TABLE_EDIT_STYLESHEET = """
    QTableWidget { color: #f4f6fb; }
    QTableWidget::item:selected {
        background-color: #34577d;
        color: #ffffff;
    }
    QTableWidget QLineEdit {
        background-color: #15191f;
        color: #f4f6fb;
        selection-background-color: #34577d;
        selection-color: #ffffff;
        border: 1px solid #718096;
        padding: 2px;
    }
"""
