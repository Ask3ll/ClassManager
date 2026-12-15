import json
import os
import random
import winsound
from configparser import ConfigParser, Error as ConfigError
from pathlib import Path
from PyQt5.QtCore import QThread, QTimer, Qt, QObject, pyqtSignal
from PyQt5.QtWidgets import QButtonGroup,QDialog, QDialogButtonBox,QGridLayout,QGroupBox,QHBoxLayout,QLabel,QMainWindow, QMessageBox,QProgressBar,QRadioButton,QScrollArea,QSpinBox,QVBoxLayout,QWidget

from ClassroomUI import *
from EditDialog import *
from Student import *
from styles import (
    action_button, central_widget, counter_label, list_row, main_window,
    name_input, radio_button, scroll_bar, smooth_scroll, student_list, student_name_label,
    delete_button as style_delete_button,
)
from Sorting import Sorter
from utils import DEMO_CLASS_JSONL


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
        self.setModal(True)
        self.setFixedSize(560, 390)

        layout = QVBoxLayout(self)
        self.title = QLabel("Перемешиваем места и ищем идеальную комбинацию")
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

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._animate)
        self.timer.start(120)

    @staticmethod
    def _cell_style(active):
        if active:
            return (
                "background: #ffe082; border: 2px solid #ff9800; "
                "border-radius: 8px; padding: 4px;"
            )
        return (
            "background: #eef3ff; border: 1px solid #9db5e8; "
            "border-radius: 8px; padding: 4px;"
        )

    def _animate(self):
        if not self.cells:
            return

        names = [str(student) for student in self.students]
        if not names:
            names = ["·"]
        random.shuffle(names)

        active_index = self.animation_step % len(self.cells)
        for index, cell in enumerate(self.cells):
            first = names[(index * 2) % len(names)]
            second = names[(index * 2 + 1) % len(names)]
            cell.setText(f"{first}\n{second}")
            cell.setStyleSheet(self._cell_style(index == active_index))
        self.animation_step += 1

    def update_progress(self, percent, score):
        self.progress_bar.setValue(percent)
        self.score_label.setText(f"Лучшая оценка: {score:.1f}")

    def closeEvent(self, event):
        self.timer.stop()
        super().closeEvent(event)


class TopSeatingsDialog(QDialog):
    def __init__(self, variants, rows, lines, parent=None):
        super().__init__(parent)
        self.variants = variants
        self.rows = rows
        self.lines = lines
        self.buttons = []

        self.setWindowTitle("Выберите рассадку")
        self.setMinimumSize(980, 520)

        layout = QVBoxLayout(self)
        heading = QLabel("Топ лучших вариантов — выберите тот, который нравится больше")
        heading.setAlignment(Qt.AlignCenter)
        heading.setStyleSheet("font-size: 16px; font-weight: bold;")
        layout.addWidget(heading)

        cards = QHBoxLayout()
        group = QButtonGroup(self)
        group.setExclusive(True)

        for index, classroom in enumerate(variants):
            card = QGroupBox(f"Вариант {index + 1}")
            card_layout = QVBoxLayout(card)

            radio = QRadioButton("Выбрать этот вариант")
            radio.setChecked(index == 0)
            group.addButton(radio, index)
            self.buttons.append(radio)
            card_layout.addWidget(radio)

            preview = QGridLayout()
            preview.setSpacing(4)
            for row in range(rows):
                for line in range(lines):
                    desk = classroom[row][line]
                    first = str(desk[0][1]) if desk[0][1] != "-" else "·"
                    second = str(desk[1][1]) if desk[1][1] != "-" else "·"
                    cell = QLabel(f"{first}\n{second}")
                    cell.setAlignment(Qt.AlignCenter)
                    cell.setMinimumSize(80, 46)
                    cell.setStyleSheet(
                        "background: #eef3ff; border: 1px solid #9db5e8; "
                        "border-radius: 6px; padding: 3px;"
                    )
                    preview.addWidget(cell, row, line)
            card_layout.addLayout(preview)
            cards.addWidget(card)

        layout.addLayout(cards)

        buttons = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel, parent=self
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    @property
    def selected_variant(self):
        for index, button in enumerate(self.buttons):
            if button.isChecked():
                return self.variants[index]
        return self.variants[0]




class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        main_window(self)
        self.setWindowTitle("Управление учениками")
        icon = self.style().standardIcon(QStyle.SP_DirHomeIcon)
        self.setWindowIcon(icon)
        self.setGeometry(*get_pos(900, 900))
        self.central_widget = QWidget()
        central_widget(self.central_widget)
        self.setCentralWidget(self.central_widget)

        self.layout = QVBoxLayout(self.central_widget)

        self.input_layout = QHBoxLayout()
        self.qle = QLineEdit(self)
        name_input(self.qle)
        self.qle.setPlaceholderText("Фамилия Имя")
        self.add_button = QPushButton("Добавить ученика", self)
        self.add_button.clicked.connect(self.add_student)
        action_button(self.add_button)
        self.input_layout.addWidget(self.qle)
        self.input_layout.addWidget(self.add_button)
        self.save_button = QPushButton("Сохранить", self)
        self.save_button.clicked.connect(self.save)
        action_button(self.save_button)
        self.input_layout.addWidget(self.save_button)

        self.counter_layout = QHBoxLayout()
        self.counter_layout.setAlignment(Qt.AlignLeft)
        self.text_counter = QLabel(self)
        counter_label(self.text_counter)
        self.text_counter.setText("Пустой класс")
        self.counter_layout.addWidget(self.text_counter)

        self.sex_layout = QHBoxLayout()
        self.sex_layout.setAlignment(Qt.AlignRight)
        self.male_radio = QRadioButton("Мальчик", self)
        self.male_radio.setChecked(True)
        radio_button(self.male_radio)

        self.female_radio = QRadioButton("Девочка", self)
        self.sex_group = QButtonGroup(self)
        self.sex_group.addButton(self.male_radio)
        self.sex_group.addButton(self.female_radio)
        radio_button(self.female_radio)
        self.sex_layout.addWidget(self.male_radio)
        self.sex_layout.addWidget(self.female_radio)

        self.layout.addLayout(self.input_layout)

        self.mix_layout = QHBoxLayout()
        self.mix_layout.addLayout(self.counter_layout)
        self.mix_layout.addLayout(self.sex_layout)
        self.layout.addLayout(self.mix_layout)


        self.student_list = QListWidget(self)
        student_list(self.student_list)
        scroll_bar(self.student_list.verticalScrollBar())
        smooth_scroll(self.student_list, duration=180)
        self.layout.addWidget(self.student_list)

        classroom_layout = QHBoxLayout()
        self.rows_input = QSpinBox()
        self.lines_input = QSpinBox()
        self.capacity_label = QLabel()
        for label_text, field, initial in (
            ("Рядов", self.rows_input, 3),
            ("Парт в ряду", self.lines_input, 6),
        ):
            field.setRange(1, 12)
            field.setValue(initial)
            label = QLabel(label_text)
            label.setBuddy(field)
            classroom_layout.addWidget(label)
            classroom_layout.addWidget(field)
            field.valueChanged.connect(self._update_capacity)
        classroom_layout.addStretch()
        classroom_layout.addWidget(self.capacity_label)
        self.layout.addLayout(classroom_layout)
        self._update_capacity()

        self.start_button = QPushButton("Рассадить учеников", self)
        self.start_button.clicked.connect(self._sort)
        action_button(self.start_button)
        self.layout.addWidget(self.start_button)

        self.students = []
        self.new_stud_id = 0
        self.save_dir = Path(os.environ["APPDATA"]) / "ClassManager"
        self.check_save()

        self.sort_thread = None
        self.sort_worker = None
        self.sorting_dialog = None
        self.classroom_window = None

    @property
    def rows(self):
        return self.rows_input.value()

    @property
    def lines(self):
        return self.lines_input.value()

    def _update_capacity(self):
        self.capacity_label.setText(f"Мест: {self.rows * self.lines * 2}")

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
        if mute and not self.save_loaded:
            return

        try:
            records = "\n".join(student.convert_to_str() for student in self.students)
            self.save_dir.mkdir(parents=True, exist_ok=True)
            (self.save_dir / "classman_save.jsonl").write_text(records, encoding="utf-8")
            settings = ConfigParser()
            settings["Classroom"] = {
                "next_id": str(self.new_stud_id),
                "rows": str(self.rows),
                "lines": str(self.lines),
            }
            with (self.save_dir / "classman_settings.ini").open("w", encoding="utf-8") as file:
                settings.write(file)
        except OSError as error:
            QMessageBox.warning(self, "Ошибка сохранения", str(error))
            return

        self.save_loaded = True
        if not mute:
            winsound.MessageBeep(winsound.MB_OK)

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
            settings_file = self.save_dir / "classman_settings.ini"
            next_id = 0
            rows, lines = self.rows, self.lines
            if settings_file.is_file():
                contents = settings_file.read_text(encoding="utf-8").strip()
                if contents.startswith("["):
                    settings = ConfigParser()
                    settings.read_string(contents)
                    next_id = settings.getint("Classroom", "next_id", fallback=0)
                    rows = settings.getint("Classroom", "rows", fallback=rows)
                    lines = settings.getint("Classroom", "lines", fallback=lines)
                else:
                    next_id = int(contents)
            students = [
                Student(self, **json.loads(line))
                for line in students_file.read_text(encoding="utf-8").splitlines()
                if line.strip()
            ]
            self.new_stud_id = max(next_id, max((student.id for student in students), default=-1) + 1)
        except (OSError, ValueError, TypeError, ConfigError) as error:
            QMessageBox.warning(self, "Ошибка загрузки сохранения", str(error))
            return

        self.students = students
        self.rows_input.setValue(rows)
        self.lines_input.setValue(lines)
        self.save_loaded = True
        self.update_student_list()

    def _sort(self):
        if self.sort_thread is not None and self.sort_thread.isRunning():
            return

        try:
            sorter = Sorter(self.rows, self.lines, self.students)
        except ValueError as error:
            QMessageBox.warning(self, "Ошибка сортировки", str(error))
            return

        self._set_sort_controls_enabled(False)
        self.sorting_dialog = SortingAnimationDialog(
            self.students, self.rows, self.lines, self
        )
        self.sorting_dialog.show()

        self.sort_thread = QThread(self)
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
        if self.sorting_dialog is not None:
            self.sorting_dialog.close()

        self._set_sort_controls_enabled(True)
        self.classroom_window = Classroom(
            variants, self, self.rows, self.lines
        )
        self.hide()
        self.classroom_window.show()

    def _sorting_failed(self, message):
        if self.sorting_dialog is not None:
            self.sorting_dialog.close()
        self._set_sort_controls_enabled(True)
        QMessageBox.critical(self, "Ошибка сортировки", message)

    def _sorting_thread_finished(self):
        self.sort_thread = None
        self.sort_worker = None

    def _set_sort_controls_enabled(self, enabled):
        self.start_button.setEnabled(enabled)
        self.add_button.setEnabled(enabled)
        self.save_button.setEnabled(enabled)
        self.rows_input.setEnabled(enabled)
        self.lines_input.setEnabled(enabled)

    def add_student(self):
        if self.qle.text() != "" and self.qle.text().lower() not in list(
                map(lambda std: str(std).lower(), self.students)) and set(
                self.qle.text().lower()) <= set(rus + " "):
            sex = "Мальчик" if self.male_radio.isChecked() else "Девочка"
            student = Student(self, self.qle.text(), sex)
            self.students.append(student)
            self.update_student_list()
            self.qle.clear()
        else:
            winsound.MessageBeep(winsound.MB_ICONASTERISK)


    @property
    def students_sorted(self):
        if not self.students:
            return self.students
        return sorted(self.students, key=get_surname)

    def closeEvent(self, a0, QCloseEvent=None):
        self.save(mute=True)
        a0.accept()

    def update_student_list(self):
        self.updateCounter()
        if not self.students:
            self.new_stud_id = 0

        scroll_bar = self.student_list.verticalScrollBar()
        scroll_position = scroll_bar.value()

        self.student_list.clear()

        for student in self.students_sorted:
            item = QListWidgetItem()
            self.student_list.addItem(item)
            widget = QWidget()
            list_row(widget)
            layout = QHBoxLayout(widget)

            name_label = QLabel(f"{student.name} ({student.sex})")
            student_name_label(name_label)
            layout.addWidget(name_label)

            edit_button = QPushButton("Редактировать")
            edit_button.clicked.connect(lambda _, s=student: self.edit_student(s))
            action_button(edit_button)
            layout.addWidget(edit_button)

            delete_button = QPushButton("Удалить")
            delete_button.clicked.connect(lambda _, s=student: self.delete_student(s))
            style_delete_button(delete_button)
            layout.addWidget(delete_button)

            self.student_list.setItemWidget(item, widget)

            item.setSizeHint(widget.sizeHint())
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

    def get_student_by_name(self, student_name):
        for student in self.students:
            if student.name == student_name:
                return student
        raise Exception(f"Student not found, name: {student_name}")

    def delete_student(self, student):
        for _student in student.friends:
            _student.del_from_friends(student)

        for _student in self.students:
            for prefer in _student.prefers:
                if isinstance(prefer, DoNotSeatWithPrefer):
                    if prefer.other_student == self:
                        _student.prefers.remove(prefer, student.id)
        self.students.remove(student)
        self.update_student_list()
