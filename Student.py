from Prefers import *


def neighboring_desks(rows, lines, row, line):
    for near_row in range(max(0, row - 1), min(rows, row + 2)):
        for near_line in range(max(0, line - 1), min(lines, line + 2)):
            if (near_row, near_line) != (row, line):
                yield near_row, near_line


class Student:
    def __init__(self, _window, name, sex, _id=None, friends=None, prefers=None):
        if _id is None:
            _id = _window.new_stud_id
            _window.new_stud_id += 1

        if friends is None:
            friends = []

        self.name = name
        self.id = int(_id)
        self.sex = sex
        if not isinstance(friends, list):
            raise ValueError("Неверный список друзей")
        self._friends = list(dict.fromkeys(int(friend) for friend in friends))
        self.window = _window

        self.prefers = PrefersList(self, from_json=prefers)

    @property
    def friends(self):
        return [self.window.get_student(friend_id) for friend_id in self._friends]

    @friends.setter
    def friends(self, friends):
        self._friends = list(dict.fromkeys(friend.id for friend in friends if friend is not self))

    def add_to_friends(self, friend):
        if friend is not self and not self.is_friend(friend):
            self._friends.append(friend.id)

    def del_from_friends(self, friend):
        if self.is_friend(friend):
            self._friends.remove(friend.id)

    def is_friend(self, student):
        return student.id in self._friends

    def forget_student(self, student):
        self.del_from_friends(student)
        self.prefers[:] = [
            prefer for prefer in self.prefers
            if not isinstance(prefer, DoNotSeatWithPrefer) or prefer.other_student_id != student.id
        ]

    @staticmethod
    def restore_relationships(students):
        by_id = {student.id: student for student in students}
        if len(by_id) != len(students):
            raise ValueError("В файле есть ученики с одинаковым идентификатором")
        for student in students:
            student.friends = [by_id[key] for key in student._friends if key in by_id]
            for friend_id in student._friends:
                by_id[friend_id].add_to_friends(student)
            excluded = student.prefers.excluded_ids()
            for other_id in excluded:
                other = by_id.get(other_id)
                if other is None or other is student:
                    student.prefers.remove(DoNotSeatWithPrefer, other_id)
                elif student.id not in other.prefers.excluded_ids():
                    other.prefers.append(DoNotSeatWithPrefer, student.id)

    def __str__(self):
        return self.name

    def __repr__(self):
        return json.dumps(
            {"name": self.name, "sex": self.sex, "_id": self.id, "friends": self._friends,
             "prefers": str(self.prefers)},
            ensure_ascii=True)

    def convert_to_str(self):
        return self.__repr__()

    def seat(self, classroom, line, row, _index) -> int:
        score = 0
        mate = classroom[row][line][1 - _index][1]
        lines = len(classroom[row])
        avoided_ids = set()

        for prefer in self.prefers:
            if isinstance(prefer, (VisionPrefer, SeatInFrontPrefer)):
                score += 25 // (line + 1) if line < 3 else -(3 * line + 1)
            elif isinstance(prefer, SeatInBackPrefer):
                if line >= lines - lines // 2:
                    score += 5 * line
                else:
                    score -= 25 // (line + 1)
            elif isinstance(prefer, SeatInMiddlePrefer):
                if (lines - 1) // 2 <= line <= lines // 2:
                    score += 20
                elif line in (0, lines - 1):
                    score -= 20
            elif isinstance(prefer, DoNotSeatWithPrefer):
                avoided_ids.add(prefer.other_student_id)
            elif mate != "-" and isinstance(prefer, SeatNextToMalePrefer):
                if mate.sex == "Мальчик":
                    score += 15
                elif mate.sex == "Девочка":
                    score -= 8
            elif mate != "-" and isinstance(prefer, SeatNextToFemalePrefer):
                if mate.sex == "Мальчик":
                    score -= 12
                elif mate.sex == "Девочка":
                    score += 15

        if mate != "-":
            if mate.id in avoided_ids:
                score -= 100
            elif self.is_friend(mate):
                score -= 50

        if self._friends or avoided_ids:
            for near_row, near_line in neighboring_desks(len(classroom), lines, row, line):
                for _, neighbor in classroom[near_row][near_line]:
                    if neighbor != "-" and (
                        neighbor.id in avoided_ids or self.is_friend(neighbor)
                    ):
                        score -= 5

        return score
