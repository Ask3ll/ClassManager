from PyQt5.QtCore import QObject, QEvent, QPropertyAnimation, QEasingCurve
from PyQt5.QtWidgets import QAbstractItemView, QListView


class SmoothScroolFilter(QObject):
    def __init__(self, scroll_widget, duration=110):
        super().__init__(scroll_widget)
        self.scroll_widget = scroll_widget
        self.duration = duration
        self.animation = None

    def eventFilter(self, watched, event):
        if event.type() != QEvent.Wheel:
            return super().eventFilter(watched, event)

        bar = self.scroll_widget.verticalScrollBar()
        delta = event.angleDelta().y() or event.pixelDelta().y()
        if not delta:
            return False

        step = max(-60, min(60, int(delta * 0.35)))
        base_value = bar.value()
        if self.animation is not None and self.animation.state() == QPropertyAnimation.Running:
            base_value = self.animation.endValue()
            self.animation.stop()
        target = max(bar.minimum(), min(bar.maximum(), int(base_value) - step))

        self.animation = QPropertyAnimation(bar, b"value", self)
        self.animation.setDuration(self.duration)
        self.animation.setStartValue(bar.value())
        self.animation.setEndValue(target)
        self.animation.setEasingCurve(QEasingCurve.OutCubic)
        self.animation.start()
        event.accept()
        return True


class SmoothListView(QListView):
    def __init__(self, parent=None, duration=110):
        super().__init__(parent)
        self._smooth_duration = duration
        self._smooth_animation = None
        self.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)

    def wheelEvent(self, event):
        delta = event.angleDelta().y() or event.pixelDelta().y()
        if not delta:
            return super().wheelEvent(event)

        bar = self.verticalScrollBar()
        step = max(-60, min(60, int(delta * 0.35)))
        base_value = bar.value()
        if (self._smooth_animation is not None
                and self._smooth_animation.state() == QPropertyAnimation.Running):
            base_value = self._smooth_animation.endValue()
            self._smooth_animation.stop()

        target = max(bar.minimum(), min(bar.maximum(), int(base_value) - step))
        if target != bar.value():
            self._smooth_animation = QPropertyAnimation(bar, b"value", self)
            self._smooth_animation.setDuration(self._smooth_duration)
            self._smooth_animation.setStartValue(bar.value())
            self._smooth_animation.setEndValue(target)
            self._smooth_animation.setEasingCurve(QEasingCurve.OutCubic)
            self._smooth_animation.start()

        event.accept()


def _set(widget, stylesheet):
    widget.setStyleSheet(stylesheet)


def main_window(widget):
    _set(widget, "QMainWindow { background: #f7f8fa; }")


def central_widget(widget):
    _set(widget, "QWidget { background: #f7f8fa; }")


def name_input(widget):
    _set(widget, """
        QLineEdit { border: 1px solid #b8bec8; border-radius: 4px; padding: 6px; background: white; }
        QLineEdit:focus { border: 1px solid #4b8dcc; }
    """)


def action_button(widget):
    _set(widget, """
        QPushButton { background: transparent; color: #111111; border: 1px solid #111111; border-radius: 4px; padding: 7px 12px; }
        QPushButton:hover { background: #eeeeee; }
        QPushButton:pressed { background: #d8d8d8; }
        QPushButton:disabled { border-color: #aaaaaa; color: #aaaaaa; }
    """)


def counter_label(widget):
    _set(widget, "QLabel { color: #4d5560; font-weight: bold; padding: 4px; }")


def radio_button(widget):
    _set(widget, "QRadioButton { spacing: 5px; color: #30343b; }")


def student_list(widget):
    _set(widget, """
        QListWidget { border: 1px solid #c8cdd5; border-radius: 4px; background: white; }
        QListWidget::item { border-bottom: 1px solid #e4e7eb; }
        QListWidget::item:selected { background: #eaf3fc; color: #20242a; }
    """)


def list_row(widget):
    _set(widget, "QWidget { background: transparent; }")


def student_name_label(widget):
    _set(widget, "QLabel { color: #252a31; padding: 5px; }")


def edit_dialog(widget):
    _set(widget, "QDialog { background: #f7f8fa; }")


def section_label(widget):
    _set(widget, "QLabel { color: #30343b; font-weight: bold; padding-top: 4px; }")


def dialog_name_input(widget):
    name_input(widget)


def scroll_area(widget):
    _set(widget, "QScrollArea { border: 1px solid #c8cdd5; background: white; }")


def scroll_content(widget):
    _set(widget, "QWidget { background: white; }")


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
        QComboBox { border: 1px solid #b8bec8; border-radius: 4px; padding: 5px; background: white; }
        QComboBox:focus { border: 1px solid #4b8dcc; }
        QComboBox::drop-down { border: 0; width: 22px; }
    """)


def preferences_list(widget):
    student_list(widget)


def preference_row(widget):
    list_row(widget)


def preference_label(widget):
    _set(widget, "QLabel { color: #30343b; padding: 4px; }")


from PyQt5.QtWidgets import QStyle


def delete_button(widget):
    widget.setText("")

    icon = widget.style().standardIcon(QStyle.SP_TrashIcon)
    widget.setIcon(icon)

    _set(
        widget,
        """
        QPushButton {
            background-color: #fee2e2;
            border: 1px solid #f87171;
            border-radius: 6px;

            /* Фиксированный компактный размер 30x30 пикселей */
            min-width: 28px;
            max-width: 28px;
            min-height: 28px;
            max-height: 28px;
            padding: 2px;
        }

        /* Эффект при наведении курсора: зажигается нежно-красный фон и рамка */
        QPushButton:hover {
            background-color: #f7abab;
            border: 1px solid #f87171;
        }

        /* Эффект при клике мышкой */
        QPushButton:pressed {
            background-color: #fca5a5;
            border: 1px solid #ef4444;
        }
    """,
    )


def input_dialog(widget):
    _set(widget, "QInputDialog { background: #f7f8fa; }")


def message_box(widget):
    _set(widget, "QMessageBox { background: #f7f8fa; } QMessageBox QLabel { color: #30343b; }")



def classroom_window(widget):
    _set(widget, "QWidget { background-color: #f1f5f9; }")


def classroom_scroll(widget):
    _set(widget, """
           QScrollArea { border: none; background: transparent; }
           QScrollBar:vertical {
               border: none;
               background: #e2e8f0;
               width: 8px;
               border-radius: 4px;
           }
           QScrollBar::handle:vertical {
               background: #cbd5e1;
               border-radius: 4px;
           }
           QScrollBar::handle:vertical:hover {
               background: #94a3b8;
           }
       """)


def classroom_window(widget):
    _set(widget, "QWidget { background-color: #f1f5f9; }")


def classroom_scroll(widget):
    _set(widget, """
        QScrollArea { border: none; background: transparent; }
        QScrollBar:vertical {
            border: none;
            background: #e2e8f0;
            width: 8px;
            border-radius: 4px;
        }
        QScrollBar::handle:vertical {
            background: #cbd5e1;
            border-radius: 4px;
        }
        QScrollBar::handle:vertical:hover {
            background: #94a3b8;
        }
        QScrollBar:horizontal {
            height: 0px; /* Отключаем горизонтальный скроллбар */
        }
    """)
    widget.setWidgetResizable(True)


def classroom_content(widget):
    _set(widget, "QWidget { background: transparent; }")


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
