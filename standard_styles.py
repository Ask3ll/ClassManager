from PyQt5.QtWidgets import QStyle

from styles import _set, classroom_content, classroom_scroll, preference_row, scroll_content


def main_window(widget):
    _set(widget, "QMainWindow { background: #f7f8fa; }")


def name_input(widget):
    _set(widget, """
        QLineEdit { border: 1px solid #b8bec8; border-radius: 4px; padding: 6px; background: white; }
        QLineEdit:focus { border: 1px solid #4b8dcc; }
    """)


def action_button(widget, primary=False):
    _set(widget, """
        QPushButton { background: transparent; color: #111111; border: 1px solid #111111; border-radius: 4px; padding: 7px 12px; }
        QPushButton:hover { background: #eeeeee; }
        QPushButton:pressed { background: #d8d8d8; }
        QPushButton:disabled { border-color: #aaaaaa; color: #aaaaaa; }
    """)


def counter_label(widget):
    _set(widget, "QLabel { color: #4d5560; font-weight: bold; padding: 4px; }")


def size_counter(widget):
    _set(widget, """
        QLabel, QPushButton, QSpinBox { font-family: "Segoe UI"; }
        QLabel { color: #33465e; font-size: 13px; font-weight: bold; }
        QSpinBox {
            background: white; color: #18395c; border: 1px solid #b6cae1;
            font-size: 16px; font-weight: bold; padding: 0;
        }
        QSpinBox:focus { border: 2px solid #3777bb; }
        QSpinBox QLineEdit { background: white; }
        QPushButton {
            background: #e8f1fc; color: #235d9f; border: 1px solid #b6cae1;
            font-size: 20px; font-weight: bold; padding: 0;
        }
        QPushButton#minus { border-top-left-radius: 8px; border-bottom-left-radius: 8px; border-right: 0; }
        QPushButton#plus { border-top-right-radius: 8px; border-bottom-right-radius: 8px; border-left: 0; }
        QPushButton:hover, QPushButton:focus { background: #d3e6fb; }
        QPushButton:pressed { background: #b7d4f5; }
        QPushButton:disabled { background: #f0f3f7; color: #9cabbc; }
    """)


def capacity_label(widget, shortage):
    color, background = ("#a82a20", "#fce5e2") if shortage else ("#146451", "#def4ec")
    _set(widget, f"""
        QLabel {{ color: {color}; background: {background}; border-radius: 8px;
                 font-family: "Segoe UI"; font-size: 14px; font-weight: bold; padding: 8px 12px; }}
    """)


def radio_button(widget):
    _set(widget, "QRadioButton { spacing: 5px; color: #30343b; }")


def student_list(widget):
    _set(widget, """
        QTableWidget { border: 1px solid #c8cdd5; border-radius: 4px; background: white;
                       color: #252a31; selection-background-color: #eaf3fc; selection-color: #20242a; }
        QTableWidget::item { border-bottom: 1px solid #e4e7eb; padding: 0 10px; }
    """)


def edit_dialog(widget):
    _set(widget, "QDialog { background: #f7f8fa; }")


def section_label(widget):
    _set(widget, "QLabel { color: #30343b; font-weight: bold; padding-top: 4px; }")


def dialog_name_input(widget):
    name_input(widget)


def scroll_area(widget):
    _set(widget, "QScrollArea { border: 1px solid #c8cdd5; background: white; }")


def friend_checkbox(widget):
    _set(widget, "QCheckBox { spacing: 6px; padding: 3px; color: #30343b; }")


def scroll_bar(widget):
    _set(widget, """
        QScrollBar:vertical { width: 6px; background: #eef1f4; margin: 0; }
        QScrollBar::handle:vertical { min-height: 18px; background: #aeb8c4; border-radius: 3px; }
        QScrollBar::handle:vertical:hover { background: #8d99a6; }
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
        QScrollBar:horizontal { height: 6px; background: #eef1f4; margin: 0; }
        QScrollBar::handle:horizontal { min-width: 18px; background: #aeb8c4; border-radius: 3px; }
        QScrollBar::handle:horizontal:hover { background: #8d99a6; }
        QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }
    """)


def preferences_combo(widget):
    _set(widget, """
        QComboBox { border: 1px solid #b8bec8; border-radius: 4px; padding: 5px; background: white; }
        QComboBox:focus { border: 1px solid #4b8dcc; }
    """)


def preferences_list(widget):
    _set(widget, """
        QListWidget { border: 1px solid #c8cdd5; border-radius: 4px; background: white; }
        QListWidget::item { border-bottom: 1px solid #e4e7eb; }
        QListWidget::item:selected { background: #eaf3fc; color: #20242a; }
    """)


def preference_label(widget):
    _set(widget, "QLabel { color: #30343b; padding: 4px; }")


def delete_button(widget):
    widget.setToolTip(widget.text())
    widget.setAccessibleName(widget.text())
    widget.setText("")
    widget.setIcon(widget.style().standardIcon(QStyle.SP_TrashIcon))
    widget.setFixedSize(34, 34)
    _set(widget, """
        QPushButton { background: #fee2e2; border: 1px solid #f87171; border-radius: 6px; }
        QPushButton:hover { background: #f7abab; }
        QPushButton:pressed { background: #fca5a5; }
    """)


def input_dialog(widget):
    _set(widget, "QInputDialog { background: #f7f8fa; }")


def classroom_window(widget):
    _set(widget, "QWidget { background-color: #f1f5f9; }")


def back_button(widget):
    _set(widget, """
        QPushButton {
            background-color: #ffffff;
            color: #475569;
            border: 1px solid #cbd5e1;
            border-radius: 6px;
            padding: 3px 10px;
            font-size: 11px;
            font-weight: 600;
            min-width: 60px;
            min-height: 22px;
        }
        QPushButton:disabled { color: #94a3b8; }
        QPushButton:hover {
            background-color: #f8fafc;
            color: #0f172a;
            border-color: #94a3b8;
        }
        QPushButton:pressed {
            background-color: #e2e8f0;
        }
    """)


def desk(widget):
    _set(widget, """
        QFrame {
            background-color: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 8px;
            padding: 2px;
        }
        QFrame[conflict="true"] {
            border: 2px solid #c2410c;
            background-color: #fff7ed;
        }
    """)


def desk_title(widget):
    _set(widget, """
        QLabel {
            color: #64748b;
            font-size: 10px;
            font-weight: 700;
            letter-spacing: 0.3px;
            padding-bottom: 1px;
        }
    """)


def student_slot(widget):
    _set(widget, """
        QLabel {
            border: 1.5px dashed #cbd5e1;
            border-radius: 5px;
            padding: 3px 4px;
            margin: 1px;
            background-color: #f8fafc;
            color: #1e293b;
            font-size: 13px;
            font-weight: 500;
            min-width: 90px;
            qproperty-wordWrap: true;
            qproperty-alignment: 'AlignCenter';
        }
        QLabel:hover {
            background-color: #eff6ff;
            border: 1.5px solid #3b82f6;
            color: #1d4ed8;
        }
    """)
