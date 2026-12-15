from PyQt5.QtCore import QObject, QEvent, QPropertyAnimation, QEasingCurve
from PyQt5.QtWidgets import QAbstractItemView


class SmoothScroolFilter(QObject):
    def __init__(self, scroll_widget, duration=110):
        super().__init__(scroll_widget)
        self.scroll_widget = scroll_widget
        self.animation = QPropertyAnimation(scroll_widget.verticalScrollBar(), b'value', self)
        self.animation.setDuration(duration)
        self.animation.setEasingCurve(QEasingCurve.OutCubic)

    def eventFilter(self, watched, event):
        if event.type() != QEvent.Wheel:
            return super().eventFilter(watched, event)

        bar = self.scroll_widget.verticalScrollBar()
        delta = event.angleDelta().y() or event.pixelDelta().y()
        if not delta:
            return False

        step = max(-60, min(60, int(delta * 0.35)))
        base_value = bar.value()
        if self.animation.state() == QPropertyAnimation.Running:
            base_value = self.animation.endValue()
            self.animation.stop()
        target = max(bar.minimum(), min(bar.maximum(), int(base_value) - step))

        self.animation.setStartValue(bar.value())
        self.animation.setEndValue(target)
        self.animation.start()
        event.accept()
        return True


def _set(widget, stylesheet):
    widget.setStyleSheet(stylesheet)


_BASE = """
    QWidget { font-family: "Segoe UI"; font-size: 14px; color: #202c38; }
    QMainWindow, QDialog { background: #f5f6f8; }
    QToolTip { color: #202c38; background: white; border: 1px solid #aeb9c4; padding: 4px; }
"""


def main_window(widget):
    _set(widget, _BASE + """
        QLabel#rosterTitle { font-size: 22px; font-weight: bold; color: #1d3349; }
    """)


def name_input(widget):
    _set(widget, """
        QLineEdit { border: 1px solid #b5c0ca; border-radius: 2px; padding: 6px 10px;
                    min-height: 20px; background: white; }
        QLineEdit:focus { border-color: #315776; }
    """)


def action_button(widget, primary=False):
    style = """
        QPushButton { background: white; color: #23384d; border: 1px solid #aebbc7;
                      border-radius: 2px; padding: 6px 14px; min-height: 20px; }
        QPushButton:hover, QPushButton:focus { background: #edf2f6; border-color: #58738b; }
        QPushButton:pressed { background: #dce5ed; }
    """
    if primary:
        style += """
            QPushButton { color: white; background: #213f5b; border-color: #213f5b; padding: 7px 16px; }
            QPushButton:hover, QPushButton:focus { background: #315774; border-color: #193550; }
            QPushButton:pressed { background: #172f46; }
        """
    _set(widget, style + """
        QPushButton:disabled { background: #edf0f3; color: #76828e; border-color: #d2d8de; }
    """)


def counter_label(widget):
    _set(widget, "QLabel { color: #556370; padding: 4px 0 0 4px; }")


def size_counter(widget):
    _set(widget, """
        QSpinBox, QPushButton { color: #243648; border: 1px solid #aebbc7; background: white; padding: 0; }
        QSpinBox { font-size: 16px; }
        QSpinBox:focus { border-color: #274c6c; }
        QPushButton { font-size: 19px; }
        QPushButton#minus { border-right: 0; }
        QPushButton#plus { border-left: 0; }
        QPushButton:hover, QPushButton:focus { background: #e4ebf1; }
        QPushButton:pressed { background: #d3dee8; }
        QPushButton:disabled { background: #f1f3f5; color: #97a2ac; }
    """)


def capacity_label(widget, shortage):
    color = "#992e25" if shortage else "#36495a"
    _set(widget, f"QLabel {{ color: {color}; }}")


def radio_button(widget):
    _set(widget, "QRadioButton { spacing: 6px; }")


def student_list(widget):
    _set(widget, """
        QTableWidget { border: 1px solid #c5ced6; background: white;
                       selection-background-color: #e3ecf4; selection-color: #122c43; }
        QTableWidget::item { border-bottom: 1px solid #e3e7eb; padding: 0 10px; }
        QHeaderView::section { border: 0; border-bottom: 1px solid #c5ced6; background: #e9edf1;
                               color: #374959; font-size: 13px; font-weight: bold; padding: 8px 10px; }
    """)


def row_actions(widget):
    _set(widget, """
        QPushButton { color: #254f74; background: transparent; border: 0; padding: 6px; font-size: 13px; }
        QPushButton#delete { color: #596672; }
        QPushButton:hover, QPushButton:focus { background: #e6ecf2; text-decoration: underline; }
        QPushButton#delete:hover, QPushButton#delete:focus { color: #922b24; background: #faf0ef; }
    """)


def edit_dialog(widget):
    _set(widget, _BASE + """
        QProgressBar { background: white; border: 1px solid #b5c0ca; text-align: center; }
        QProgressBar::chunk { background: #b7cbdc; }
    """)


def section_label(widget):
    _set(widget, "QLabel { color: #2f4152; font-weight: bold; padding-top: 4px; }")


def dialog_name_input(widget):
    name_input(widget)


def scroll_area(widget):
    _set(widget, "QScrollArea { border: 1px solid #c5ced6; background: white; }")


def scroll_content(widget):
    _set(widget, "QWidget { background: white; }")


def friend_checkbox(widget):
    _set(widget, "QCheckBox { spacing: 8px; padding: 2px; }")


def scroll_bar(widget):
    _set(widget, """
        QScrollBar:vertical { width: 9px; background: #eef1f4; margin: 0; }
        QScrollBar::handle:vertical { min-height: 18px; background: #aeb8c4; border-radius: 1px; }
        QScrollBar::handle:vertical:hover { background: #8d99a6; }
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
        QScrollBar:horizontal { height: 9px; background: #eef1f4; margin: 0; }
        QScrollBar::handle:horizontal { min-width: 18px; background: #aeb8c4; border-radius: 1px; }
        QScrollBar::handle:horizontal:hover { background: #8d99a6; }
        QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }
    """)


def smooth_scroll(widget, duration=110):
    if isinstance(widget, QAbstractItemView):
        widget.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        widget.setHorizontalScrollMode(QAbstractItemView.ScrollPerPixel)
    for bar in (widget.verticalScrollBar(), widget.horizontalScrollBar()):
        bar.setSingleStep(1)
    wheel_filter = SmoothScroolFilter(widget, duration)
    widget.installEventFilter(wheel_filter)
    widget.viewport().installEventFilter(wheel_filter)
    widget.setProperty("smooth_wheel_filter", wheel_filter)


def preferences_combo(widget):
    _set(widget, """
        QComboBox { border: 1px solid #b5c0ca; border-radius: 2px; padding: 6px; background: white; }
        QComboBox:focus { border-color: #315776; }
    """)


def preferences_list(widget):
    _set(widget, """
        QListWidget { border: 1px solid #c5ced6; background: white; }
        QListWidget::item { border-bottom: 1px solid #e3e7eb; }
        QListWidget::item:selected { background: #e3ecf4; }
    """)


def preference_row(widget):
    _set(widget, "QWidget { background: transparent; }")


def preference_label(widget):
    _set(widget, "QLabel { color: #243648; padding: 2px; }")


def delete_button(widget):
    _set(widget, """
        QPushButton { background: transparent; color: #555f6b; font-size: 13px; border: 0; padding: 4px; }
        QPushButton:hover, QPushButton:focus { color: #922b24; text-decoration: underline; }
    """)


def input_dialog(widget):
    edit_dialog(widget)


def classroom_window(widget):
    _set(widget, _BASE + """
        QTabWidget::pane { border: 1px solid #c5ced6; background: #f4f6f8; }
        QTabBar::tab { background: #e7ebef; color: #495967; padding: 7px 14px;
                       border-top: 2px solid transparent; margin-right: 2px; }
        QTabBar::tab:selected { background: white; color: #1e3e5a; border-top-color: #254f74; }
        QTabBar::tab:hover:!selected { background: #dde4ea; }
    """)


def classroom_scroll(widget):
    _set(widget, "QScrollArea { border: none; background: transparent; }")
    widget.setWidgetResizable(True)


def classroom_content(widget):
    _set(widget, "QWidget { background: transparent; }")


def back_button(widget):
    action_button(widget)


def desk(widget):
    _set(widget, """
        QFrame { background: white; border: 1px solid #bfcbd5; }
        QFrame[conflict="true"] { border: 2px solid #a03b2e; background: #fdf2ef; }
    """)


def desk_title(widget):
    _set(widget, """
        QLabel { border: none; background: transparent; color: #516375; font-size: 12px; }
    """)


def student_slot(widget):
    _set(widget, """
        QLabel {
            border: none; border-top: 1px solid #dfe4e9;
            padding: 3px 4px; background: transparent; color: #1c3043;
            min-width: 90px; qproperty-wordWrap: true;
        }
        QLabel:hover { background: #e6edf3; }
    """)
