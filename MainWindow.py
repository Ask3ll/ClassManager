import json
import os
import random
import winsound
from configparser import ConfigParser, Error as ConfigError
from io import StringIO
from pathlib import Path

from PyQt5.QtCore import QIODevice, QObject, QSaveFile, QThread, QTimer, Qt, pyqtSignal
from PyQt5.QtGui import QColor, QFont
from PyQt5.QtWidgets import (
    QApplication, QButtonGroup, QDialog, QGridLayout, QHBoxLayout, QLabel,
    QAbstractItemView, QHeaderView, QLineEdit, QTableWidget, QTableWidgetItem, QMainWindow, QMessageBox,
    QProgressBar, QPushButton, QRadioButton, QScrollArea, QSpinBox,
    QVBoxLayout, QWidget,
)

from ClassroomUI import Classroom
from EditDialog import EditStudentDialog
from Student import Student
import standard_styles
import styles as strict_styles
from styles import smooth_scroll
from window_icons import dialog_icon, window_icon
from Sorting import Sorter
from utils import DEMO_CLASS_JSONL, get_pos, get_surname, validated_name


def write_atomic(path, text):
    file = QSaveFile(str(path))
    data = text.encode("utf-8")
    if not file.open(QIODevice.WriteOnly):
        raise OSError(file.errorString())
    if file.write(data) != len(data) or not file.commit():
        raise OSError(file.errorString())


class SettingsDialog(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("Настройки")
        dialog_icon(self, "settings")
        theme = parent.theme
        theme.edit_dialog(self)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.setSpacing(10)
        heading = QLabel("Дизайн интерфейса")
        heading.setStyleSheet("font: bold 16px 'Segoe UI'; color: #23384d;")
        layout.addWidget(heading)
        self.standard = QRadioButton("Стандартный")
        self.strict = QRadioButton("Строгий")
        self.standard.setChecked(not parent.strict)
        self.strict.setChecked(parent.strict)
        for button, description in (
            (self.standard, "Список с подписями «Друзей» и «Пожеланий» рядом с именем."),
            (self.strict, "Таблица с отдельными столбцами для друзей и пожеланий."),
        ):
            button.setStyleSheet("font: bold 14px 'Segoe UI'; spacing: 7px;")
            layout.addWidget(button)
            note = QLabel(description)
            note.setStyleSheet("font: 13px 'Segoe UI'; color: #526170; padding-left: 20px;")
            layout.addWidget(note)
        layout.addSpacing(8)
        buttons = QHBoxLayout()
        buttons.addStretch()
        cancel = QPushButton("Отмена")
        cancel.clicked.connect(self.reject)
        theme.action_button(cancel)
        buttons.addWidget(cancel)
        apply = QPushButton("Применить")
        apply.clicked.connect(self.accept)
        apply.setDefault(True)
        theme.action_button(apply, primary=True)
        buttons.addWidget(apply)
        layout.addLayout(buttons)
        self.setFixedSize(self.sizeHint())

    @property
    def design(self):
        return "strict" if self.strict.isChecked() else "standard"


class SortingWorker(QObject):
    progress = pyqtSignal(int, float)
    finished = pyqtSignal(object)
    failed = pyqtSignal(str)

    def __init__(self, sorter):
        super().__init__()
        self.sorter = sorter

    def run(self):
        try:
            variants = self.sorter.sort_variants(
                top_n=3,
                cancelled=QThread.currentThread().isInterruptionRequested,
                progress_callback=lambda percent, score: self.progress.emit(
                    percent, score
                ),
            )
        except Exception as error:
            self.failed.emit(str(error))
        else:
            self.finished.emit(variants)


class SortingAnimationDialog(QDialog):
    def __init__(self, students, rows, lines, parent=None):
        super().__init__(parent)
        self.students = list(students)
        self.rows = rows
        self.lines = lines
        self.cells = []
        self.animation_step = 0

        self.setWindowTitle("Сортируем рассадку")
        dialog_icon(self, "sort")
        self.theme = getattr(parent, "theme", standard_styles)
        self.theme.edit_dialog(self)
        self.setModal(True)
        self.resize(600, 450)

        layout = QVBoxLayout(self)
        self.title = QLabel("Подбираем рассадку")
        self.title.setAlignment(Qt.AlignCenter)
        self.title.setStyleSheet("font-size: 16px; font-weight: bold;")
        layout.addWidget(self.title)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        layout.addWidget(self.progress_bar)

        self.score_label = QLabel("Оценка пока считается...")
        self.score_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.score_label)

        preview = QWidget()
        preview_layout = QGridLayout(preview)
        preview_layout.setSpacing(6)
        for row in range(rows):
            for line in range(lines):
                cell = QLabel("·\n·")
                cell.setAlignment(Qt.AlignCenter)
                cell.setMinimumSize(70, 42)
                cell.setStyleSheet(self._cell_style(False))
                preview_layout.addWidget(cell, line, row)
                self.cells.append(cell)
        preview_scroll = QScrollArea()
        preview_scroll.setWidgetResizable(True)
        preview_scroll.setWidget(preview)
        layout.addWidget(preview_scroll)

        self.cancel_button = QPushButton("Отменить")
        self.theme.action_button(self.cancel_button)
        self.cancel_button.clicked.connect(self.reject)
        layout.addWidget(self.cancel_button)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._animate)
        self.timer.start(120)

    def _cell_style(self, active):
        if self.theme is standard_styles:
            if active:
                return "background: #ffe082; border: 2px solid #ff9800; border-radius: 8px; padding: 4px;"
            return "background: #eef3ff; border: 1px solid #9db5e8; border-radius: 8px; padding: 4px;"
        if active:
            return "background: #e4edf5; border: 1px solid #355772; padding: 4px;"
        return "background: white; border: 1px solid #cbd2da; padding: 4px;"

    def _animate(self):
        if not self.cells:
            return

        names = [str(student) for student in self.students]
        names.extend(["·"] * (len(self.cells) * 2 - len(names)))
        random.shuffle(names)

        active_index = self.animation_step % len(self.cells)
        for index, cell in enumerate(self.cells):
            first = names[index * 2]
            second = names[index * 2 + 1]
            cell.setText(f"{first}\n{second}")
            cell.setStyleSheet(self._cell_style(index == active_index))
        self.animation_step += 1

    def update_progress(self, percent, score):
        self.progress_bar.setValue(percent)
        self.score_label.setText(f"Лучшая оценка: {score:.0f}")

    def reject(self):
        self.timer.stop()
        super().reject()


class ClassroomCounter(QWidget):
    def __init__(self, title, initial):
        super().__init__()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self.field = QSpinBox()
        self.field.setRange(1, 12)
        self.field.setValue(initial)
        self.field.setAccessibleName(title)
        self.field.setButtonSymbols(QSpinBox.NoButtons)
        self.field.setAlignment(Qt.AlignCenter)
        self.field.setFixedSize(44, 36)
        label = QLabel(title)
        label.setBuddy(self.field)
        layout.addWidget(label)
        layout.addSpacing(8)
        self.minus = QPushButton("−")
        self.plus = QPushButton("+")
        self.minus.setObjectName("minus")
        self.plus.setObjectName("plus")
        self.minus.setAccessibleName(f"{title} — уменьшить")
        self.plus.setAccessibleName(f"{title} — увеличить")
        for button in (self.minus, self.plus):
            button.setFixedSize(36, 36)
            button.setAutoRepeat(True)
            button.setCursor(Qt.PointingHandCursor)
        layout.addWidget(self.minus)
        layout.addWidget(self.field)
        layout.addWidget(self.plus)
        self.minus.clicked.connect(self.field.stepDown)
        self.plus.clicked.connect(self.field.stepUp)
        self.field.valueChanged.connect(self._update_buttons)
        self._update_buttons(initial)

    def _update_buttons(self, value):
        self.minus.setEnabled(value > self.field.minimum())
        self.plus.setEnabled(value < self.field.maximum())


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Управление учениками")
        self.setWindowIcon(window_icon("roster"))
        self.setGeometry(*get_pos(900, 900))
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.layout = QVBoxLayout(self.central_widget)

        self.header = QHBoxLayout()
        self.input_layout = QHBoxLayout()
        self.search_layout = QHBoxLayout()
        self.layout.addLayout(self.header)
        self.layout.addLayout(self.input_layout)
        self.layout.addLayout(self.search_layout)
        self.title = QLabel("Список класса", self.central_widget)
        self.title.setObjectName("rosterTitle")
        self.text_counter = QLabel()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Поиск по фамилии или имени")
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.filter_students)
        self.save_button = QPushButton("Сохранить")
        self.save_button.setShortcut("Ctrl+S")
        self.save_button.clicked.connect(self.save)
        self.settings_button = QPushButton(window_icon("settings"), "Настройки")
        self.settings_button.clicked.connect(self.open_settings)

        self.qle = QLineEdit()
        self.qle.returnPressed.connect(self.add_student)
        self.add_button = QPushButton("Добавить ученика")
        self.add_button.clicked.connect(self.add_student)
        self.male_radio = QRadioButton("Мальчик")
        self.male_radio.setChecked(True)
        self.female_radio = QRadioButton("Девочка")
        self.sex_group = QButtonGroup(self)
        self.sex_group.addButton(self.male_radio)
        self.sex_group.addButton(self.female_radio)

        self.no_results = QLabel("По вашему запросу ученики не найдены.")
        self.no_results.hide()
        self.layout.addWidget(self.no_results)

        self.student_list = QTableWidget(0, 5)
        self.student_list.setHorizontalHeaderLabels(["Фамилия и имя", "Пол", "Друзья", "Пожелания", "Действия"])
        self.student_list.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.student_list.setSelectionMode(QAbstractItemView.SingleSelection)
        self.student_list.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.student_list.setShowGrid(False)
        self.student_list.verticalHeader().hide()
        columns = self.student_list.horizontalHeader()
        columns.setHighlightSections(False)
        columns.setSectionsClickable(False)
        columns.setSectionResizeMode(QHeaderView.Fixed)
        columns.setSectionResizeMode(0, QHeaderView.Stretch)
        columns.setMinimumSectionSize(78)
        self.student_list.horizontalHeaderItem(0).setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        smooth_scroll(self.student_list, duration=180)
        self.layout.addWidget(self.student_list)

        self.classroom_layout = QHBoxLayout()
        self.layout.addLayout(self.classroom_layout)
        self.rows_counter = ClassroomCounter("Рядов", 3)
        self.lines_counter = ClassroomCounter("Парт в ряду", 6)
        self.rows_input = self.rows_counter.field
        self.lines_input = self.lines_counter.field
        self.capacity_label = QLabel()
        for counter in (self.rows_counter, self.lines_counter):
            self.classroom_layout.addWidget(counter)
            counter.field.valueChanged.connect(self._update_capacity)
        self.classroom_layout.addStretch()
        self.classroom_layout.addWidget(self.capacity_label, 0, Qt.AlignVCenter)
        self.start_button = QPushButton("Рассадить учеников")
        self.start_button.clicked.connect(self._sort)

        self.students = []
        self.new_stud_id = 0
        self.save_dir = Path(os.environ["APPDATA"]) / "ClassManager"
        self.sort_thread = None
        self.sort_worker = None
        self.sorting_dialog = None
        self.classroom_window = None
        self.design = None
        self.check_save()
        self.qle.setFocus()

    @property
    def strict(self):
        return self.design == "strict"

    def open_settings(self):
        dialog = SettingsDialog(self)
        if dialog.exec_() == QDialog.Accepted and dialog.design != self.design:
            self.change_design(dialog.design)
        dialog.deleteLater()

    def change_design(self, design):
        if not self.save_loaded or design not in ("standard", "strict"):
            return False
        try:
            self._write_settings(design)
        except OSError as error:
            QMessageBox.warning(self, "Настройки не сохранены", str(error))
            return False
        selected = self.student_list.currentRow()
        self._apply_design(design)
        self.update_student_list()
        if selected >= 0 and not self.student_list.isRowHidden(selected):
            self.student_list.selectRow(selected)
        return True

    def _apply_design(self, design):
        self.design = design
        theme = self.theme = strict_styles if self.strict else standard_styles
        theme.main_window(self)
        theme.counter_label(self.text_counter)
        theme.name_input(self.qle)
        theme.name_input(self.search)
        for button in (self.save_button, self.settings_button, self.add_button):
            theme.action_button(button)
        for radio in (self.male_radio, self.female_radio):
            theme.radio_button(radio)
        for counter in (self.rows_counter, self.lines_counter):
            counter.setStyleSheet("")
            theme.size_counter(counter)
        self.classroom_layout.setSpacing(16 if self.strict else 20)
        theme.action_button(self.start_button, primary=True)
        for line in (self.header, self.input_layout, self.search_layout):
            while line.count():
                line.takeAt(0)
        self.layout.removeWidget(self.start_button)
        self.classroom_layout.removeWidget(self.start_button)
        self.title.setVisible(self.strict)
        if self.strict:
            self.layout.setContentsMargins(18, 14, 18, 16)
            self.layout.setSpacing(12)
            self.input_layout.setSpacing(16)
            self.search.setMinimumWidth(220)
            self.qle.setPlaceholderText("Фамилия и имя нового ученика")
            self.header.addWidget(self.title)
            self.header.addWidget(self.text_counter)
            self.header.addStretch()
            self.header.addWidget(self.search)
            self.header.addWidget(self.save_button)
            self.header.addWidget(self.settings_button)
            self.input_layout.addWidget(self.qle)
            self.input_layout.addWidget(self.male_radio)
            self.input_layout.addWidget(self.female_radio)
            self.input_layout.addWidget(self.add_button)
            self.classroom_layout.addWidget(self.start_button)
        else:
            self.layout.setContentsMargins(9, 9, 9, 9)
            self.layout.setSpacing(6)
            self.input_layout.setSpacing(6)
            self.search.setMinimumWidth(0)
            self.qle.setPlaceholderText("Фамилия Имя")
            self.header.addWidget(self.qle)
            self.header.addWidget(self.add_button)
            self.header.addWidget(self.save_button)
            self.header.addWidget(self.settings_button)
            self.input_layout.addWidget(self.text_counter)
            self.input_layout.addStretch()
            self.input_layout.addWidget(self.male_radio)
            self.input_layout.addWidget(self.female_radio)
            self.search_layout.addWidget(self.search)
            self.layout.addWidget(self.start_button)

        theme.student_list(self.student_list)
        theme.scroll_bar(self.student_list.verticalScrollBar())
        self.student_list.horizontalHeader().setVisible(self.strict)
        self.student_list.verticalHeader().setDefaultSectionSize(40 if self.strict else 56)
        self.student_list.setColumnHidden(1, not self.strict)
        widths = (106, 88, 122, 182) if self.strict else (106, 96, 124, 186)
        for column, width in enumerate(widths, 1):
            self.student_list.setColumnWidth(column, width)
        self._update_capacity()

    @property
    def rows(self):
        return self.rows_input.value()

    @property
    def lines(self):
        return self.lines_input.value()

    def _update_capacity(self):
        capacity = self.rows * self.lines * 2
        missing = len(self.students) - capacity
        text = f"Мест: {capacity}"
        if missing > 0:
            separator = "\n" if self.strict else "  ·  "
            text += f"{separator}Не хватает: {missing}"
        self.capacity_label.setText(text)
        self.theme.capacity_label(self.capacity_label, missing > 0)
        self.start_button.setEnabled(bool(self.students) and missing <= 0)

    def updateCounter(self):
        n = len(self.students)
        n100 = n % 100
        n10 = n % 10
        if n == 0:
            self.text_counter.setText("Пустой класс")
            return

        if 11 <= n100 <= 14:
            self.text_counter.setText(f"{n} учеников")
            return
        if n10 == 1:
            self.text_counter.setText(f"{n} ученик")
            return
        if 2 <= n10 <= 4:
            self.text_counter.setText(f"{n} ученика")
            return

        self.text_counter.setText(f"{n} учеников")

    def save(self, mute=False):
        if not self.save_loaded:
            return False

        try:
            records = "\n".join(student.convert_to_str() for student in self.students)
            self.save_dir.mkdir(parents=True, exist_ok=True)
            write_atomic(self.save_dir / "classman_save.jsonl", records)
            self._write_settings(self.design)
        except OSError as error:
            QMessageBox.warning(self, "Ошибка сохранения", str(error))
            return False

        if not mute:
            winsound.MessageBeep(winsound.MB_OK)
        return True

    def _write_settings(self, design):
        settings = ConfigParser()
        settings["Classroom"] = {
            "next_id": str(self.new_stud_id),
            "rows": str(self.rows),
            "lines": str(self.lines),
        }
        settings["Interface"] = {"design": design}
        buffer = StringIO()
        settings.write(buffer)
        write_atomic(self.save_dir / "classman_settings.ini", buffer.getvalue())

    def _read_settings(self):
        path = self.save_dir / "classman_settings.ini"
        if not path.is_file():
            return 0, 3, 6, "standard"
        contents = path.read_text(encoding="utf-8-sig").strip()
        if not contents.startswith("["):
            return int(contents or 0), 3, 6, "standard"
        settings = ConfigParser()
        settings.read_string(contents)
        next_id = settings.getint("Classroom", "next_id", fallback=0)
        rows = settings.getint("Classroom", "rows", fallback=3)
        lines = settings.getint("Classroom", "lines", fallback=6)
        if not (1 <= rows <= self.rows_input.maximum() and 1 <= lines <= self.lines_input.maximum()):
            raise ValueError("Размер класса вне допустимого диапазона")
        design = settings.get("Interface", "design", fallback="standard", raw=True)
        if design not in ("standard", "strict"):
            design = "standard"
        return next_id, rows, lines, design

    def check_save(self):
        self.save_loaded = False
        try:
            self.save_dir.mkdir(parents=True, exist_ok=True)
            students_file = self.save_dir / "classman_save.jsonl"
            if not students_file.exists():
                try:
                    with students_file.open("x", encoding="utf-8", newline="\n") as demo_file:
                        demo_file.write(DEMO_CLASS_JSONL)
                except FileExistsError:
                    pass
            students = []
            for number, line in enumerate(students_file.read_text(encoding="utf-8-sig").splitlines(), 1):
                if not line.strip():
                    continue
                try:
                    student = Student(self, **json.loads(line))
                    if not isinstance(student.name, str) or not isinstance(student.sex, str):
                        raise ValueError("Неверное имя или пол")
                    students.append(student)
                except (ValueError, TypeError, OverflowError) as error:
                    raise ValueError(f"Ошибка в строке {number}: {error}") from error
            Student.restore_relationships(students)
        except (OSError, ValueError) as error:
            if self.design is None:
                self._apply_design("standard")
            self.central_widget.setEnabled(False)
            QMessageBox.warning(
                self, "Ошибка загрузки класса",
                f"{error}\n\nФайл сохранён без изменений. Проверьте его и перезапустите программу.",
            )
            return

        try:
            next_id, rows, lines, design = self._read_settings()
        except (OSError, ValueError, ConfigError, OverflowError):
            next_id, rows, lines, design = 0, 3, 6, "standard"
            QMessageBox.warning(self, "Настройки класса", "Не удалось прочитать настройки. Размер класса сброшен.")
        if self.design != design:
            self._apply_design(design)
        self.rows_input.setValue(rows)
        self.lines_input.setValue(lines)
        self.central_widget.setEnabled(True)
        self.students = students
        self.new_stud_id = max(next_id, max((student.id for student in students), default=-1) + 1)
        self.save_loaded = True
        self.update_student_list()

    def _sort(self):
        if self.sort_thread is not None or not self.students:
            return

        try:
            sorter = Sorter(self.rows, self.lines, self.students)
        except ValueError as error:
            QMessageBox.warning(self, "Ошибка сортировки", str(error))
            return

        self.central_widget.setEnabled(False)
        self.sorting_dialog = SortingAnimationDialog(
            self.students, self.rows, self.lines, self
        )
        self.sort_thread = QThread(self)
        self.sorting_dialog.rejected.connect(self.sort_thread.requestInterruption)
        self.sorting_dialog.show()
        self.sort_worker = SortingWorker(sorter)
        self.sort_worker.moveToThread(self.sort_thread)

        self.sort_thread.started.connect(self.sort_worker.run)
        self.sort_worker.progress.connect(self.sorting_dialog.update_progress)
        self.sort_worker.finished.connect(self._sorting_finished)
        self.sort_worker.failed.connect(self._sorting_failed)
        self.sort_worker.finished.connect(self.sort_thread.quit)
        self.sort_worker.failed.connect(self.sort_thread.quit)
        self.sort_thread.finished.connect(self.sort_worker.deleteLater)
        self.sort_thread.finished.connect(self._sorting_thread_finished)
        self.sort_thread.finished.connect(self.sort_thread.deleteLater)
        self.sort_thread.start()

    def _sorting_finished(self, variants):
        if not self.sorting_dialog.isVisible() or not variants:
            return
        self.sorting_dialog.accept()
        self.classroom_window = Classroom(variants, self, self.rows, self.lines)
        self.classroom_window.show()
        self.hide()

    def _sorting_failed(self, message):
        self.sorting_dialog.accept()
        QMessageBox.critical(self, "Ошибка сортировки", message)

    def _sorting_thread_finished(self):
        self.sorting_dialog.deleteLater()
        self.sorting_dialog = None
        self.sort_thread = None
        self.sort_worker = None
        self.central_widget.setEnabled(True)

    def add_student(self):
        try:
            name = validated_name(self.qle.text(), self.students)
        except ValueError as error:
            QMessageBox.warning(self, "Ученик не добавлен", str(error))
            self.qle.setFocus()
            return

        sex = "Мальчик" if self.male_radio.isChecked() else "Девочка"
        self.students.append(Student(self, name, sex))
        self.search.clear()
        self.update_student_list()
        self.qle.clear()
        self.qle.setFocus()

    @property
    def students_sorted(self):
        return sorted(self.students, key=get_surname)

    def closeEvent(self, event):
        if self.sort_thread is not None:
            self.sorting_dialog.reject()
            self.sort_thread.finished.connect(self.close)
            event.ignore()
        elif self.save_loaded and not self.save(mute=True):
            event.ignore()
        else:
            event.accept()

    def filter_students(self):
        terms = self.search.text().casefold().replace("ё", "е").split()
        has_matches = False
        for index in range(self.student_list.rowCount()):
            item = self.student_list.item(index, 0)
            name = item.data(Qt.UserRole)
            matches = all(term in name for term in terms)
            self.student_list.setRowHidden(index, not matches)
            has_matches |= matches
        self.no_results.setVisible(bool(terms) and not has_matches)

    def update_student_list(self):
        self.updateCounter()
        self._update_capacity()
        if not self.students:
            self.new_stud_id = 0

        scroll_bar = self.student_list.verticalScrollBar()
        scroll_position = scroll_bar.value()

        self.student_list.clearContents()
        self.student_list.setRowCount(len(self.students))
        detail_font = QFont("Segoe UI")
        detail_font.setPixelSize(13)
        for row, student in enumerate(self.students_sorted):
            name = student.name if self.strict else f"{student.name} ({student.sex})"
            item = QTableWidgetItem(name)
            item.setData(Qt.UserRole, get_surname(student))
            item.setToolTip(student.name)
            self.student_list.setItem(row, 0, item)
            sex = QTableWidgetItem(student.sex)
            sex.setTextAlignment(Qt.AlignCenter)
            self.student_list.setItem(row, 1, sex)
            for column, entries in enumerate((student.friends, student.prefers), 2):
                details = QTableWidgetItem(str(len(entries)))
                if not self.strict:
                    label = "Друзей" if column == 2 else "Пожеланий"
                    details.setText(f"{label}: {len(entries)}")
                    details.setForeground(QColor("#495767"))
                    details.setFont(detail_font)
                details.setTextAlignment(Qt.AlignCenter)
                details.setToolTip("\n".join(map(str, entries)))
                self.student_list.setItem(row, column, details)

            widget = QWidget()
            layout = QHBoxLayout(widget)
            layout.setContentsMargins(6, 3, 6, 3)
            layout.setSpacing(2 if self.strict else 6)
            edit_button = QPushButton("Изменить" if self.strict else "Редактировать")
            edit_button.clicked.connect(lambda _, s=student: self.edit_student(s))
            layout.addWidget(edit_button)

            delete_button = QPushButton("Удалить")
            delete_button.setObjectName("delete")
            delete_button.clicked.connect(lambda _, s=student: self.delete_student(s))
            layout.addWidget(delete_button)
            if self.strict:
                self.theme.row_actions(widget)
            else:
                self.theme.action_button(edit_button)
                self.theme.delete_button(delete_button)
            self.student_list.setCellWidget(row, 4, widget)
            if row == 0:
                self.student_list.setColumnWidth(4, max(self.student_list.columnWidth(4), widget.sizeHint().width() + 20))
        self.filter_students()
        scroll_bar.setValue(scroll_position)

    def edit_student(self, student):
        dialog = EditStudentDialog(student, self.students, self)
        if dialog.exec_() == QDialog.Accepted:
            self.update_student_list()

    def get_student(self, student_id):
        student_id = int(student_id)
        for student in self.students:
            if student.id == student_id:
                return student
        raise Exception(f"Student not found, id: {student_id}")

    def delete_student(self, student):
        answer = QMessageBox.question(
            self, "Удаление ученика", f"Удалить ученика «{student.name}» и все связи с ним?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if answer != QMessageBox.Yes:
            return

        for other in self.students:
            other.forget_student(student)
        self.students.remove(student)
        self.update_student_list()
