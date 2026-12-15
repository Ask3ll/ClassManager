from PyQt5.QtWidgets import QWidget, QVBoxLayout, QPushButton, QLabel, QScrollArea, \
    QDialog, QLineEdit, QListWidget, QListView, QInputDialog, QHBoxLayout, QListWidgetItem, QCheckBox, \
    QComboBox, QMessageBox, QStyle, QRadioButton, QButtonGroup
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor

from utils import *
from Prefers import *
from styles import (
    action_button, dialog_name_input, edit_dialog, friend_checkbox,
    input_dialog, message_box, preference_label, preference_row,
    preferences_combo, preferences_list, scroll_bar, smooth_scroll, scroll_content, section_label,
    delete_button as style_delete_button,
    scroll_area as style_scroll_area, radio_button
)



class EditStudentDialog(QDialog):
    def __init__(self, student, students, parent=None):
        super().__init__(parent)
        edit_dialog(self)

        self.setWindowTitle("Редактировать ученика")
        self.setGeometry(*get_pos(400, 600))
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowContextHelpButtonHint)
        self.student = student
        self.students = students

        layout = QVBoxLayout(self)

        self.name_input = QLineEdit(self.student.name, self)
        dialog_name_input(self.name_input)
        layout.addWidget(QLabel("Имя:"))
        layout.addWidget(self.name_input)

        self.sex_layout = QHBoxLayout()

        self.sex_layout.setAlignment(Qt.AlignCenter)
        self.male_radio = QRadioButton("Мальчик", self)
        self.female_radio = QRadioButton("Девочка", self)
        if student.sex == "Мальчик":
            self.male_radio.setChecked(True)
        else:
            self.female_radio.setChecked(True)
        radio_button(self.male_radio)

        self.sex_group = QButtonGroup(self)
        self.sex_group.addButton(self.male_radio)
        self.sex_group.addButton(self.female_radio)
        radio_button(self.female_radio)
        self.sex_layout.addWidget(self.male_radio)
        self.sex_layout.addWidget(self.female_radio)

        layout.addLayout(self.sex_layout)

        layout.addWidget(QLabel("Друзья:"))

        scroll_area = QScrollArea(self)
        style_scroll_area(scroll_area)
        scroll_bar(scroll_area.verticalScrollBar())
        scroll_bar(scroll_area.horizontalScrollBar())
        smooth_scroll(scroll_area)
        scroll_widget = QWidget()
        scroll_content(scroll_widget)
        self.friends_layout = QVBoxLayout(scroll_widget)
        self.friends_layout.setAlignment(Qt.AlignTop)
        self.friend_checkboxes = []
        for other_student in self.students:
            if other_student != self.student:
                checkbox = QCheckBox(other_student.name, self)
                friend_checkbox(checkbox)
                checkbox.setChecked(other_student in self.student.friends)
                self.friend_checkboxes.append((checkbox, other_student))
                self.friends_layout.addWidget(checkbox)

        scroll_area.setWidget(scroll_widget)
        scroll_area.setWidgetResizable(True)
        layout.addWidget(scroll_area)

        layout.addWidget(QLabel("Пожелания:"))
        self.prefers_combo = QComboBox(self)
        preferences_combo(self.prefers_combo)

        items = list(map(str, all_prefers))
        items.insert(0, "-")
        self.prefers_combo.addItems(items)

        self.prefers_combo.currentTextChanged.connect(self.handle_prefer_change)

        if len(self.students) <= 1:
            index = self.prefers_combo.findText(DoNotSeatWithPrefer().text)
            if index != -1:
                self.prefers_combo.setItemData(index, QColor(Qt.gray), Qt.TextColorRole)
                self.prefers_combo.model().item(index).setEnabled(False)

        layout.addWidget(self.prefers_combo)

        self.add_prefer_button = QPushButton("Добавить пожелание", self)
        self.add_prefer_button.clicked.connect(self.add_prefer)
        action_button(self.add_prefer_button)
        layout.addWidget(self.add_prefer_button)

        self.prefers_list = QListWidget(self)
        preferences_list(self.prefers_list)
        scroll_bar(self.prefers_list.verticalScrollBar())
        smooth_scroll(self.prefers_list)
        layout.addWidget(QLabel("Текущие пожелания:"))
        layout.addWidget(self.prefers_list)

        buttons_layout = QHBoxLayout()
        save_button = QPushButton("Сохранить", self)
        save_button.clicked.connect(self.save_changes)
        action_button(save_button)
        buttons_layout.addWidget(save_button)
        layout.addLayout(buttons_layout)

        self.update_prefers_list()
        self.update_prefers_combo()

        for label in self.findChildren(QLabel):
            section_label(label)

    def disable_prefer(self, prefer):
        index = self.prefers_combo.findText(prefer().text)
        if index != -1:
            self.prefers_combo.setItemData(index, QColor(Qt.gray), Qt.TextColorRole)
            self.prefers_combo.model().item(index).setEnabled(False)

    def update_prefers_combo(self):
        self.prefers_combo.blockSignals(True)

        for i in range(self.prefers_combo.count()):
            text = self.prefers_combo.itemText(i)
            if text in self.student.prefers:
                self.prefers_combo.setItemData(i, QColor(Qt.gray), Qt.TextColorRole)

                self.prefers_combo.model().item(i).setEnabled(False)
            else:
                self.prefers_combo.setItemData(i, QColor(Qt.black), Qt.TextColorRole)

                self.prefers_combo.model().item(i).setEnabled(True)

        if len(self.students) <= 1:
            self.disable_prefer(DoNotSeatWithPrefer)

        if SeatNextToMalePrefer in self.student.prefers:
            self.disable_prefer(SeatNextToFemalePrefer)

        if SeatNextToFemalePrefer in self.student.prefers:
            self.disable_prefer(SeatNextToMalePrefer)

        if VisionPrefer in self.student.prefers:
            self.disable_prefer(SeatInBackPrefer)
            self.disable_prefer(SeatInMiddlePrefer)
            self.disable_prefer(SeatInFrontPrefer)

        if SeatInBackPrefer in self.student.prefers:
            self.disable_prefer(VisionPrefer)
            self.disable_prefer(SeatInMiddlePrefer)
            self.disable_prefer(SeatInFrontPrefer)

        if SeatInMiddlePrefer in self.student.prefers:
            self.disable_prefer(VisionPrefer)
            self.disable_prefer(SeatInBackPrefer)
            self.disable_prefer(SeatInFrontPrefer)

        if SeatInFrontPrefer in self.student.prefers:
            self.disable_prefer(VisionPrefer)
            self.disable_prefer(SeatInBackPrefer)
            self.disable_prefer(SeatInMiddlePrefer)

        others = []
        for prefer in self.student.prefers:
            if isinstance(prefer, DoNotSeatWithPrefer):
                others.append(prefer.other_student)
        if len(others) == len(self.student.window.students) - 1:
            self.disable_prefer(DoNotSeatWithPrefer)

        self.prefers_combo.setCurrentIndex(0)
        self.prefers_combo.blockSignals(False)

    def handle_prefer_change(self, text):
        if text != "-":
            prefer = prefers_dict[text]
            if prefer is DoNotSeatWithPrefer:
                dialog = QInputDialog(self)
                input_dialog(dialog)
                dialog.setOkButtonText("Выбрать")
                dialog.setCancelButtonText("Отмена")
                dialog.setWindowFlags(
                    dialog.windowFlags() & ~Qt.WindowContextHelpButtonHint)
                dialog.setWindowTitle("Выберите ученика")
                dialog.setLabelText("Ученик:")

                exclude = [self.student]
                for prefer in self.student.prefers:
                    if isinstance(prefer, DoNotSeatWithPrefer):
                        exclude.append(prefer.other_student)

                dialog.setOption(QInputDialog.UseListViewForComboBoxItems)
                dialog.setComboBoxItems([s.name for s in self.students if s not in exclude])
                list_view = dialog.findChild(QListView)
                if list_view:
                    smooth_scroll(list_view, duration=180)
                if dialog.exec_() == QDialog.Accepted:
                    student = dialog.textValue()
                    if student:
                        other_student = self.parent().get_student_by_name(student)
                        self.student.prefers.append(DoNotSeatWithPrefer, other_student.id)
                        other_student.prefers.append(DoNotSeatWithPrefer, self.student.id)

                        self.update_prefers_list()
                        self.update_prefers_combo()

    def add_prefer(self):
        if self.prefers_combo.currentText() != "-":
            prefer = prefers_dict[self.prefers_combo.currentText()]

            if isinstance(prefer, DoNotSeatWithPrefer):
                self.handle_prefer_change(prefer.__str__())
            elif prefer and prefer not in self.student.prefers:
                self.student.prefers.append(prefer)
                self.update_prefers_list()
                self.update_prefers_combo()

    def update_prefers_list(self):
        self.prefers_list.clear()
        for prefer in self.student.prefers:
            item = QListWidgetItem()
            self.prefers_list.addItem(item)

            widget = QWidget()
            preference_row(widget)
            layout = QHBoxLayout(widget)

            prefer_label = QLabel(str(prefer))
            preference_label(prefer_label)
            layout.addWidget(prefer_label)

            delete_button = QPushButton("Удалить", self)
            delete_button.clicked.connect(lambda _, p=prefer: self.delete_prefer(p))
            style_delete_button(delete_button)
            layout.addWidget(delete_button)

            self.prefers_list.setItemWidget(item, widget)

            item.setSizeHint(widget.sizeHint())

    def delete_prefer(self, prefer):
        if prefer in self.student.prefers:
            if isinstance(prefer, DoNotSeatWithPrefer):
                self.student.prefers.remove(DoNotSeatWithPrefer, prefer.other_student_id)
                name = prefer.other_student.name
                for student in self.students:
                    if name == student.name:
                        student.prefers.remove(DoNotSeatWithPrefer, self.student.id)
                        break
            else:
                self.student.prefers.remove(prefer)
            self.update_prefers_list()
            self.update_prefers_combo()

    def save_changes(self):
        self.student.friends = []
        for checkbox, other_student in self.friend_checkboxes:
            if checkbox.isChecked():
                self.student.add_to_friends(other_student)
                if self.student not in other_student.friends:
                    other_student.add_to_friends(self.student)
            elif not checkbox.isChecked():
                if self.student in other_student.friends:
                    other_student.del_from_friends(self.student)
        if (self.name_input.text() != "" and self.name_input.text().lower() not in list(
                map(lambda std: str(std).lower(), self.students)) and set(
            self.name_input.text().lower()) <= set(rus + " ")) or self.name_input.text() == self.student.name:

            self.student.name = self.name_input.text()
            if self.male_radio.isChecked():
                self.student.sex = "Мальчик"
            else:
                self.student.sex = "Девочка"
            self.accept()
        else:
            msg = QMessageBox(self)
            message_box(msg)
            msg.setIcon(QMessageBox.Critical)
            msg.setWindowTitle("Имя не сохранено")
            msg.setText("Некорректное имя")

            msg.setWindowIcon(self.style().standardIcon(QStyle.SP_MessageBoxWarning))

            msg.exec_()
