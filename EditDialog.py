from PyQt5.QtWidgets import QWidget, QVBoxLayout, QPushButton, QLabel, QScrollArea, \
    QDialog, QLineEdit, QListWidget, QListView, QInputDialog, QHBoxLayout, QListWidgetItem, QCheckBox, \
    QComboBox, QMessageBox, QRadioButton, QButtonGroup
from PyQt5.QtCore import Qt

from utils import get_pos, validated_name
from window_icons import dialog_icon
from Prefers import *
from styles import smooth_scroll
import standard_styles


class EditStudentDialog(QDialog):
    def __init__(self, student, students, parent=None):
        super().__init__(parent)
        self.theme = getattr(parent, "theme", standard_styles)
        self.theme.edit_dialog(self)

        self.setWindowTitle("Редактировать ученика")
        self.setGeometry(*get_pos(460, 660))
        dialog_icon(self, "edit")
        self.student = student
        self.students = students
        self.preferences = PrefersList(student, str(student.prefers))

        layout = QVBoxLayout(self)

        self.name_input = QLineEdit(self.student.name, self)
        self.theme.dialog_name_input(self.name_input)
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
        self.theme.radio_button(self.male_radio)

        self.sex_group = QButtonGroup(self)
        self.sex_group.addButton(self.male_radio)
        self.sex_group.addButton(self.female_radio)
        self.theme.radio_button(self.female_radio)
        self.sex_layout.addWidget(self.male_radio)
        self.sex_layout.addWidget(self.female_radio)

        layout.addLayout(self.sex_layout)

        self.friends_label = QLabel()
        layout.addWidget(self.friends_label)

        scroll_area = QScrollArea(self)
        self.theme.scroll_area(scroll_area)
        self.theme.scroll_bar(scroll_area.verticalScrollBar())
        self.theme.scroll_bar(scroll_area.horizontalScrollBar())
        smooth_scroll(scroll_area)
        scroll_widget = QWidget()
        self.theme.scroll_content(scroll_widget)
        self.friends_layout = QVBoxLayout(scroll_widget)
        self.friends_layout.setAlignment(Qt.AlignTop)
        self.friend_checkboxes = []
        for other_student in self.students:
            if other_student != self.student:
                checkbox = QCheckBox(other_student.name, self)
                self.theme.friend_checkbox(checkbox)
                checkbox.setChecked(self.student.is_friend(other_student))
                checkbox.toggled.connect(self.update_friend_count)
                self.friend_checkboxes.append((checkbox, other_student))
                self.friends_layout.addWidget(checkbox)
        self.update_friend_count()

        scroll_area.setWidget(scroll_widget)
        scroll_area.setWidgetResizable(True)
        layout.addWidget(scroll_area, 3)

        layout.addWidget(QLabel("Пожелания:"))
        self.prefers_combo = QComboBox(self)
        self.theme.preferences_combo(self.prefers_combo)

        items = list(map(str, all_prefers))
        items.insert(0, "-")
        self.prefers_combo.addItems(items)

        layout.addWidget(self.prefers_combo)

        self.add_prefer_button = QPushButton("Добавить пожелание", self)
        self.add_prefer_button.clicked.connect(self.add_prefer)
        self.theme.action_button(self.add_prefer_button)
        layout.addWidget(self.add_prefer_button)

        self.prefers_list = QListWidget(self)
        self.theme.preferences_list(self.prefers_list)
        self.theme.scroll_bar(self.prefers_list.verticalScrollBar())
        smooth_scroll(self.prefers_list)
        layout.addWidget(QLabel("Текущие пожелания:"))
        layout.addWidget(self.prefers_list, 2)

        buttons_layout = QHBoxLayout()
        save_button = QPushButton("Сохранить", self)
        save_button.clicked.connect(self.save_changes)
        self.theme.action_button(save_button, primary=True)
        cancel_button = QPushButton("Отмена", self)
        cancel_button.clicked.connect(self.reject)
        self.theme.action_button(cancel_button)
        buttons_layout.addWidget(cancel_button)
        buttons_layout.addWidget(save_button)
        save_button.setDefault(True)
        layout.addLayout(buttons_layout)

        self.update_prefers_list()
        self.update_prefers_combo()

        for label in self.findChildren(QLabel, options=Qt.FindDirectChildrenOnly):
            self.theme.section_label(label)

    def update_friend_count(self):
        count = sum(box.isChecked() for box, _ in self.friend_checkboxes)
        self.friends_label.setText(f"Друзей: {count}")

    def update_prefers_combo(self):
        positions = (VisionPrefer, SeatInBackPrefer, SeatInMiddlePrefer, SeatInFrontPrefer)
        neighbors = (SeatNextToMalePrefer, SeatNextToFemalePrefer)
        disabled = set()
        for group in (positions, neighbors):
            if any(prefer in self.preferences for prefer in group):
                disabled.update(group)
        if len(self.preferences.excluded_ids()) >= len(self.students) - 1:
            disabled.add(DoNotSeatWithPrefer)

        for index in range(1, self.prefers_combo.count()):
            prefer = prefers_dict[self.prefers_combo.itemText(index)]
            self.prefers_combo.model().item(index).setEnabled(prefer not in disabled)
        self.prefers_combo.setCurrentIndex(0)

    def add_prefer(self):
        prefer = prefers_dict.get(self.prefers_combo.currentText())
        if prefer is None:
            return

        if prefer is DoNotSeatWithPrefer:
            excluded = self.preferences.excluded_ids()
            candidates = {
                other.name: other for other in self.students
                if other is not self.student and other.id not in excluded
            }
            if not candidates:
                return
            dialog = QInputDialog(self)
            self.theme.input_dialog(dialog)
            dialog.setOkButtonText("Выбрать")
            dialog.setCancelButtonText("Отмена")
            dialog.setWindowTitle("Выберите ученика")
            dialog_icon(dialog, "choose")
            dialog.setLabelText("Ученик:")
            dialog.setOption(QInputDialog.UseListViewForComboBoxItems)
            dialog.setComboBoxItems(list(candidates))
            dialog.setComboBoxEditable(False)
            list_view = dialog.findChild(QListView)
            if list_view:
                smooth_scroll(list_view, duration=180)
            if dialog.exec_() != QDialog.Accepted:
                return
            other = candidates.get(dialog.textValue())
            if other is None:
                return
            self.preferences.append(prefer, other.id)
        elif prefer not in self.preferences:
            self.preferences.append(prefer)
        self.update_prefers_list()
        self.update_prefers_combo()

    def update_prefers_list(self):
        self.prefers_list.clear()
        for prefer in self.preferences:
            item = QListWidgetItem()
            self.prefers_list.addItem(item)

            widget = QWidget()
            self.theme.preference_row(widget)
            layout = QHBoxLayout(widget)
            layout.setContentsMargins(8, 3, 8, 3)

            prefer_label = QLabel(str(prefer))
            self.theme.preference_label(prefer_label)
            layout.addWidget(prefer_label, 1)

            delete_button = QPushButton("Удалить", self)
            delete_button.clicked.connect(lambda _, p=prefer: self.delete_prefer(p))
            self.theme.delete_button(delete_button)
            layout.addWidget(delete_button)

            self.prefers_list.setItemWidget(item, widget)

            item.setSizeHint(widget.sizeHint())

    def delete_prefer(self, prefer):
        self.preferences.remove(prefer)
        self.update_prefers_list()
        self.update_prefers_combo()

    def save_changes(self):
        try:
            name = validated_name(self.name_input.text(), self.students, self.student)
        except ValueError as error:
            QMessageBox.warning(self, "Имя не сохранено", str(error))
            self.name_input.setFocus()
            return

        excluded = self.preferences.excluded_ids()
        for checkbox, other in self.friend_checkboxes:
            if checkbox.isChecked():
                other.add_to_friends(self.student)
            else:
                other.del_from_friends(self.student)

            if other.id in excluded:
                if self.student.id not in other.prefers.excluded_ids():
                    other.prefers.append(DoNotSeatWithPrefer, self.student.id)
            else:
                other.prefers.remove(DoNotSeatWithPrefer, self.student.id)

        self.student.friends = [other for checkbox, other in self.friend_checkboxes if checkbox.isChecked()]
        self.student.prefers = self.preferences
        self.student.name = name
        self.student.sex = "Мальчик" if self.male_radio.isChecked() else "Девочка"
        self.accept()
