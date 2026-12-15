from html import escape

from PyQt5.QtPrintSupport import QPrintDialog, QPrinter
from PyQt5.QtWidgets import (
    QApplication,
    QDialog,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QTabBar,
    QTabWidget,
    QUndoCommand,
    QUndoGroup,
    QUndoStack,
    QVBoxLayout,
    QWidget,
)
from PyQt5.QtCore import Qt, QMimeData, QSaveFile, QIODevice, QFileInfo
from PyQt5.QtGui import QDrag, QKeySequence, QPageLayout, QPdfWriter, QTextDocument

from utils import get_pos
from window_icons import window_icon
from styles import smooth_scroll


class Classroom(QWidget):
    def __init__(self, classrooms, window, rows, lines):
        super().__init__()
        self.theme = window.theme
        self.theme.classroom_window(self)
        self.w = window
        self.rows = rows
        self.lines = lines
        self.custom_tab_number = 0
        self.history = QUndoGroup(self)
        self.tabs = QTabWidget()
        self.tabs.setTabsClosable(True)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self.tabs.currentChanged.connect(self._activate_history)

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
        self.setWindowIcon(window_icon("seating"))
        self.setGeometry(*get_pos(1000, 900, 0, -25))

        layout = QVBoxLayout(self)
        toolbar = QHBoxLayout()
        back = QPushButton("← Назад")
        self.theme.back_button(back)
        back.clicked.connect(self.close)
        toolbar.addWidget(back)
        toolbar.addStretch()
        for action, shortcut, label in (
            (self.history.createUndoAction(self), QKeySequence.Undo, "Отменить"),
            (self.history.createRedoAction(self), QKeySequence.Redo, "Повторить"),
        ):
            action.setShortcuts(shortcut)
            self.addAction(action)
            button = QPushButton(label)
            self.theme.back_button(button)
            button.setEnabled(action.isEnabled())
            button.setToolTip(f"{label} перестановку ({action.shortcut().toString()})")
            action.changed.connect(lambda a=action, b=button: b.setEnabled(a.isEnabled()))
            button.clicked.connect(action.trigger)
            toolbar.addWidget(button)

        pdf_button = QPushButton("Сохранить PDF…")
        self.theme.back_button(pdf_button)
        pdf_button.clicked.connect(self.export_pdf)
        toolbar.addWidget(pdf_button)
        print_button = QPushButton("Печать…")
        print_button.setShortcut(QKeySequence.Print)
        self.theme.back_button(print_button)
        print_button.clicked.connect(self.print_current_seating)
        toolbar.addWidget(print_button)
        layout.addLayout(toolbar)
        layout.addWidget(self.tabs)

        for index, classroom in enumerate(variants):
            tab = SeatingTab(self, classroom, self.rows, self.lines)
            position = self.tabs.addTab(tab, f"Вариант {index + 1}")
            for side in (QTabBar.LeftSide, QTabBar.RightSide):
                self.tabs.tabBar().setTabButton(position, side, None)

    def _activate_history(self, index):
        tab = self.tabs.widget(index)
        self.history.setActiveStack(tab.undo_stack if tab else None)

    def export_pdf(self):
        title = self.tabs.tabText(self.tabs.currentIndex())
        path, _ = QFileDialog.getSaveFileName(
            self, "Сохранить рассадку", f"Рассадка — {title}.pdf", "PDF (*.pdf)"
        )
        if not path:
            return
        if not path.lower().endswith(".pdf"):
            path += ".pdf"
            if QFileInfo.exists(path) and QMessageBox.question(
                self, "Сохранить PDF", f"Заменить файл {path}?", QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            ) != QMessageBox.Yes:
                return

        output = QSaveFile(path)
        if output.open(QIODevice.WriteOnly):
            writer = QPdfWriter(output)
            writer.setTitle(f"Рассадка учеников — {title}")
            if self.rows > 4:
                writer.setPageOrientation(QPageLayout.Landscape)
            document = self.tabs.currentWidget().print_document(title)
            document.print_(writer)
            del writer
            if output.size() > 0 and output.commit():
                return
        QMessageBox.warning(self, "Ошибка экспорта PDF", output.errorString())

    def print_current_seating(self):
        tab = self.tabs.currentWidget()
        if tab is None:
            return

        title = self.tabs.tabText(self.tabs.currentIndex())
        printer = QPrinter(QPrinter.HighResolution)
        if self.rows > 4:
            printer.setPageOrientation(QPageLayout.Landscape)
        printer.setDocName(f"Рассадка учеников — {title}")
        dialog = QPrintDialog(printer, self)
        dialog.setWindowTitle("Печать рассадки")
        dialog.setWindowIcon(window_icon("print"))
        if dialog.exec_() != QDialog.Accepted:
            return

        if printer.isValid():
            document = tab.print_document(title)
            document.print_(printer)
            if printer.printerState() != QPrinter.Error:
                return

        QMessageBox.warning(self, "Печать рассадки", "Не удалось напечатать рассадку.")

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

    def closeEvent(self, event):
        self.w.show()
        super().closeEvent(event)


class SwapCommand(QUndoCommand):
    def __init__(self, tab, first, second):
        super().__init__()
        self.tab = tab
        self.first = first
        self.second = second

    def redo(self):
        first_row, first_line, first_slot = self.first
        second_row, second_line, second_slot = self.second
        board = self.tab.classroom
        if first_slot is None:
            first, second = board[first_row], board[second_row]
            first[first_line], second[second_line] = second[second_line], first[first_line]
        else:
            first, second = board[first_row][first_line], board[second_row][second_line]
            first[first_slot], second[second_slot] = second[second_slot], first[first_slot]
        self.tab.arrange_students()

    def undo(self):
        self.redo()


class SeatingTab(QWidget):
    def __init__(self, owner, classroom, rows, lines, is_custom=False):
        super().__init__(owner)
        self.owner = owner
        self.classroom = classroom
        self.rows = rows
        self.lines = lines
        self.is_custom = is_custom
        self.undo_stack = QUndoStack(self)
        self.undo_stack.setUndoLimit(100)
        owner.history.addStack(self.undo_stack)
        self.desks = []
        self.init_ui()

    def print_document(self, title):
        pages = []
        for start in range(0, self.rows, 6):
            columns = range(start, min(start + 6, self.rows))
            header = "".join(
                f'<th width="{100 / len(columns):.3f}%">Ряд {row + 1}</th>'
                for row in columns
            )
            table_rows = []
            for line in range(self.lines):
                cells = []
                for row in columns:
                    names = [
                        "—" if student == "-" else escape(str(student))
                        for _, student in self.classroom[row][line]
                    ]
                    cells.append(
                        f'<td align="center"><b>Парта {line + 1}</b><br>'
                        f'{names[0]}<br>{names[1]}</td>'
                    )
                table_rows.append("<tr>" + "".join(cells) + "</tr>")

            page_break = ' style="page-break-before:always"' if start else ""
            pages.append(
                f'<h1 align="center"{page_break}>Рассадка учеников</h1>'
                f'<p align="center">{escape(title)}</p>'
                '<p align="center"><b>Доска</b></p>'
                '<table width="100%" border="1" cellspacing="0" cellpadding="5">'
                f'<thead><tr>{header}</tr></thead><tbody>{"".join(table_rows)}</tbody>'
                '</table>'
            )

        document = QTextDocument()
        document.setHtml("".join(pages))
        return document

    def init_ui(self):
        scroll = QScrollArea()
        self.owner.theme.classroom_scroll(scroll)
        self.owner.theme.scroll_bar(scroll.verticalScrollBar())
        self.owner.theme.scroll_bar(scroll.horizontalScrollBar())
        smooth_scroll(scroll)
        scroll.setAlignment(Qt.AlignCenter)

        content = QWidget()
        self.owner.theme.classroom_content(content)
        grid = QGridLayout(content)
        grid.setContentsMargins(6, 6, 6, 6)
        grid.setHorizontalSpacing(18)
        grid.setVerticalSpacing(10)

        for col in range(self.rows):
            for row in range(self.lines):
                desk = Desk(row, col, self)
                self.desks.append(desk)
                grid.addWidget(desk, row, col)
        scroll.setWidget(content)

        layout = QVBoxLayout(self)
        self.conflicts = QLabel()
        self.conflicts.setStyleSheet("color: #9a3412; padding: 4px;")
        layout.addWidget(self.conflicts)
        layout.addWidget(scroll)
        self.arrange_students()

    def find_child_desk(self, row, col):
        if 0 <= row < self.lines and 0 <= col < self.rows:
            return self.desks[col * self.lines + row]
        return None

    def arrange_students(self):
        conflicts = 0
        for desk in self.desks:
            first, second = (slot[1] for slot in self.classroom[desk.col][desk.row])
            desk.slot1.setText(str(first))
            desk.slot2.setText(str(second))
            conflict = (
                first != "-" and second != "-"
                and (second.id in first.prefers.excluded_ids() or first.id in second.prefers.excluded_ids())
            )
            if conflict:
                conflicts += 1
            if desk.property("conflict") != conflict:
                desk.setProperty("conflict", conflict)
                desk.style().unpolish(desk)
                desk.style().polish(desk)
                desk.setToolTip("Этих учеников нельзя сажать вместе" if conflict else "")
        self.conflicts.setText(f"Парты с нарушением запрета на соседство: {conflicts}. Пересадите учеников.")
        self.conflicts.setVisible(conflicts > 0)

    def swap_desks(self, source_desk, target_desk):
        if source_desk is None or source_desk is target_desk:
            return
        first = self.classroom[source_desk.col][source_desk.row]
        second = self.classroom[target_desk.col][target_desk.row]
        if all(slot[1] == "-" for slot in first + second):
            return
        self._swap(source_desk, None, target_desk, None)

    def swap_slots(self, source_desk, source_slot, target_desk, target_slot):
        if source_desk is None or source_slot not in (0, 1) or target_slot not in (0, 1):
            return
        if source_desk is target_desk and source_slot == target_slot:
            return
        if self.classroom[source_desk.col][source_desk.row][source_slot][1] == "-":
            return
        self._swap(source_desk, source_slot, target_desk, target_slot)

    def _swap(self, source, source_slot, target, target_slot):
        custom = self.owner.tab_for_edit(self)
        first = (source.col, source.row, source_slot)
        second = (target.col, target.row, target_slot)
        custom.undo_stack.push(SwapCommand(custom, first, second))


class Desk(QFrame):
    def __init__(self, row, col, classroom):
        super().__init__()
        self.theme = classroom.owner.theme
        self.theme.desk(self)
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

        layout = QVBoxLayout()
        layout.setSpacing(5)
        layout.setContentsMargins(12, 5, 12, 5)

        separator = "   ·   " if self.classroom.owner.w.strict else "\n"
        title = QLabel(f"Ряд {self.col + 1}{separator}Парта {self.row + 1}")
        title.setAlignment(Qt.AlignCenter)
        self.theme.desk_title(title)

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
            drag.deleteLater()

    def dragEnterEvent(self, event):
        if isinstance(event.source(), Desk) and event.source().classroom is self.classroom:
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
        self.setTextFormat(Qt.PlainText)
        self.setAlignment(Qt.AlignCenter)
        rparent.theme.student_slot(self)
        self.setMinimumSize(80, 28)
        self.setAcceptDrops(True)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton and self.text() not in ("", "-"):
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
            drag.deleteLater()

    def dragEnterEvent(self, event):
        source = event.source()
        if isinstance(source, StudentLabel):
            source = source.rparent
        if isinstance(source, Desk) and source.classroom is self.rparent.classroom:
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
                if not mime.hasFormat("slot_idx"):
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
