from PyQt5.QtWidgets import (
    QApplication,
    QFrame,
    QGridLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)
from PyQt5.QtCore import Qt, QMimeData
from PyQt5.QtGui import QDrag

from utils import *
from styles import (
    back_button,
    classroom_content,
    classroom_scroll,
    classroom_window,
    desk as style_desk,
    desk_title,
    scroll_bar,
    smooth_scroll,
    student_slot,
)


class Classroom(QWidget):
    def __init__(self, classrooms, window, rows, lines):
        super().__init__()
        classroom_window(self)
        self.w = window
        self.rows = rows
        self.lines = lines
        self.custom_tab_number = 0
        self.tabs = QTabWidget()
        self.tabs.setTabsClosable(True)
        self.tabs.tabCloseRequested.connect(self.close_tab)

        if self._is_variants_list(classrooms):
            variants = classrooms
        else:
            variants = [classrooms]

        self.init_ui(variants)

    @staticmethod
    def _is_variants_list(value):
        try:
            return isinstance(value[0][0][0][0], list)
        except (IndexError, TypeError):
            return False

    @staticmethod
    def _copy_classroom(classroom):
        return [
            [[slot.copy() for slot in desk] for desk in row]
            for row in classroom
        ]

    def init_ui(self, variants):
        self.setWindowTitle("Рассадка учеников")
        self.setGeometry(*get_pos(1000, 900, 0, -25))

        layout = QVBoxLayout(self)
        back = QPushButton("<-- Назад")
        back.setFixedSize(70, 24)
        back_button(back)
        back.clicked.connect(self.back)
        layout.addWidget(back)
        layout.addWidget(self.tabs)

        for index, classroom in enumerate(variants):
            tab = SeatingTab(self, classroom, self.rows, self.lines)
            self.tabs.addTab(tab, f"Вариант {index + 1}")

    def tab_for_edit(self, source_tab):
        if source_tab.is_custom:
            return source_tab

        self.custom_tab_number += 1
        copy = self._copy_classroom(source_tab.classroom)
        tab = SeatingTab(
            self,
            copy,
            self.rows,
            self.lines,
            is_custom=True,
        )
        self.tabs.addTab(tab, f"Моя версия {self.custom_tab_number}")
        self.tabs.setCurrentWidget(tab)
        return tab

    def close_tab(self, index):
        tab = self.tabs.widget(index)
        if not getattr(tab, "is_custom", False):
            return
        self.tabs.removeTab(index)
        tab.deleteLater()

    def back(self):
        self.w.show()
        self.close()


class SeatingTab(QWidget):
    def __init__(self, owner, classroom, rows, lines, is_custom=False):
        super().__init__(owner)
        self.owner = owner
        self.classroom = classroom
        self.rows = rows
        self.lines = lines
        self.is_custom = is_custom
        self.desks = []
        self.init_ui()

    def init_ui(self):
        scroll = QScrollArea()
        classroom_scroll(scroll)
        scroll_bar(scroll.verticalScrollBar())
        scroll_bar(scroll.horizontalScrollBar())
        smooth_scroll(scroll)
        scroll.setAlignment(Qt.AlignCenter)

        content = QWidget()
        classroom_content(content)
        grid = QGridLayout(content)
        grid.setHorizontalSpacing(100)
        grid.setVerticalSpacing(15)

        for col in range(self.rows):
            for row in range(self.lines):
                desk = Desk(row, col, self)
                self.desks.append(desk)
                grid.addWidget(desk, row, col)
        scroll.setWidget(content)

        layout = QVBoxLayout(self)
        layout.addWidget(scroll)
        self.arrange_students()

    def find_child_desk(self, row, col):
        for desk in self.desks:
            if desk.row == row and desk.col == col:
                return desk
        return None

    def arrange_students(self):
        for desk in self.desks:
            desk.slot1.setText("")
            desk.slot2.setText("")

        for row in range(self.rows):
            for line in range(self.lines):
                desk = self.find_child_desk(line, row)
                desk.slot1.setText(str(self.classroom[row][line][0][1]))
                desk.slot2.setText(str(self.classroom[row][line][1][1]))

    def swap_desks(self, source_desk, target_desk):
        if source_desk is target_desk:
            return

        custom = self.owner.tab_for_edit(self)
        source = custom.find_child_desk(source_desk.row, source_desk.col)
        target = custom.find_child_desk(target_desk.row, target_desk.col)
        first = custom.classroom[source.col][source.row]
        second = custom.classroom[target.col][target.row]
        custom.classroom[source.col][source.row] = second
        custom.classroom[target.col][target.row] = first
        custom.arrange_students()

    def swap_slots(self, source_desk, source_slot, target_desk, target_slot):
        if source_desk is target_desk and source_slot == target_slot:
            return

        custom = self.owner.tab_for_edit(self)
        source = custom.find_child_desk(source_desk.row, source_desk.col)
        target = custom.find_child_desk(target_desk.row, target_desk.col)
        first = custom.classroom[source.col][source.row][source_slot]
        second = custom.classroom[target.col][target.row][target_slot]
        custom.classroom[source.col][source.row][source_slot] = second
        custom.classroom[target.col][target.row][target_slot] = first
        custom.arrange_students()


class Desk(QFrame):
    def __init__(self, row, col, classroom):
        super().__init__()
        style_desk(self)
        self.slot1 = None
        self.slot2 = None
        self.row = row
        self.col = col
        self.classroom = classroom
        self.setup_ui()
        self.setAcceptDrops(True)

    def setup_ui(self):
        self.setFrameStyle(QFrame.Box | QFrame.Raised)
        self.setLineWidth(2)
        self.setStyleSheet("background-color: #f0f0f0;")
        style_desk(self)

        layout = QVBoxLayout()
        layout.setSpacing(5)
        layout.setContentsMargins(50, 5, 50, 5)

        title = QLabel(f"Ряд {self.col + 1}\nПарта {self.row + 1}")
        title.setAlignment(Qt.AlignCenter)
        desk_title(title)

        self.slot1 = StudentLabel(rparent=self)
        self.slot1.slot_index = 0
        self.slot2 = StudentLabel(rparent=self)
        self.slot2.slot_index = 1

        layout.addWidget(title)
        layout.addWidget(self.slot1)
        layout.addWidget(self.slot2)
        self.setLayout(layout)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            drag = QDrag(self)
            mime = QMimeData()
            mime.setText("Desk")
            mime.setData("desk_pos", f"{self.row},{self.col}".encode())
            drag.setMimeData(mime)
            drag.exec_(Qt.MoveAction)

    def dragEnterEvent(self, event):
        if event.mimeData().hasText() and event.mimeData().text() == "Desk":
            event.acceptProposedAction()
            QApplication.setOverrideCursor(Qt.OpenHandCursor)

    def dragLeaveEvent(self, event):
        QApplication.restoreOverrideCursor()

    def dropEvent(self, event):
        mime = event.mimeData()
        if mime.hasText() and mime.text() == "Desk":
            try:
                row, col = map(
                    int, mime.data("desk_pos").data().decode().split(",")
                )
                source = self.classroom.find_child_desk(row, col)
                self.classroom.swap_desks(source, self)
                event.acceptProposedAction()
            except Exception as error:
                print(f"Error: {error}")
        QApplication.restoreOverrideCursor()


class StudentLabel(QLabel):
    def __init__(self, rparent: Desk, text=""):
        super().__init__(text, rparent)
        self.rparent = rparent
        self.setAlignment(Qt.AlignCenter)
        student_slot(self)
        self.setMinimumSize(80, 30)
        self.setAcceptDrops(True)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton and self.text():
            drag = QDrag(self)
            mime = QMimeData()
            mime.setText(self.text())
            mime.setData(
                "desk_pos",
                f"{self.rparent.row},{self.rparent.col}".encode(),
            )
            mime.setData("slot_idx", str(self.slot_index).encode())
            drag.setMimeData(mime)
            drag.exec_(Qt.MoveAction)

    def dragEnterEvent(self, event):
        if event.mimeData().hasText():
            event.acceptProposedAction()
            QApplication.setOverrideCursor(Qt.OpenHandCursor)

    def dragLeaveEvent(self, event):
        QApplication.restoreOverrideCursor()

    def dropEvent(self, event):
        mime = event.mimeData()
        if mime.hasText():
            try:
                row, col = map(
                    int, mime.data("desk_pos").data().decode().split(",")
                )
                source = self.rparent.classroom.find_child_desk(row, col)
                if mime.text() == "Desk":
                    self.rparent.classroom.swap_desks(source, self.rparent)
                else:
                    source_slot = int(mime.data("slot_idx").data().decode())
                    self.rparent.classroom.swap_slots(
                        source,
                        source_slot,
                        self.rparent,
                        self.slot_index,
                    )
                event.acceptProposedAction()
            except Exception as error:
                print(f"Error: {error}")
        QApplication.restoreOverrideCursor()
