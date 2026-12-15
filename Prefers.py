import json


class Prefer:
    def __init__(self, text, student=None):
        self.student = None
        if student:
            self.student = student

        self.text = text

    def serialize(self):
        return self.__class__.__name__

    def __repr__(self):
        return self.text

    def __str__(self):
        return self.__repr__()

    def delete(self):
        if self.student:
            self.student.prefers.remove(self)


class VisionPrefer(Prefer):
    def __init__(self, student=None):
        super().__init__("Зрение", student)


class DoNotSeatWithPrefer(Prefer):
    def __init__(self, student=None, other_student_id=None):
        if not student and not other_student_id:
            super().__init__("Нельзя сажать с этим учеником", student)
        else:
            super().__init__("Нельзя сажать с ", student)
        self.other_student_id = other_student_id
        self.other_student = None

    def __repr__(self):
        if self.other_student_id is not None:
            self.other_check()
            return self.text + self.other_student.name
        else:
            return self.text

    def serialize(self):
        return [self.__class__.__name__, self.other_student_id]

    def other_check(self):
        if not self.other_student:
            self.other_student = self.student.window.get_student(self.other_student_id)


class SeatNextToMalePrefer(Prefer):
    def __init__(self, student=None):
        super().__init__("Лучше сидеть с мальчиком", student)


class SeatNextToFemalePrefer(Prefer):
    def __init__(self, student=None):
        super().__init__("Лучше сидеть с девочкой", student)


class SeatInBackPrefer(Prefer):
    def __init__(self, student=None):
        super().__init__("Лучше сидеть сзади", student)


class SeatInMiddlePrefer(Prefer):
    def __init__(self, student=None):
        super().__init__("Лучше сидеть в середине", student)


class SeatInFrontPrefer(Prefer):
    def __init__(self, student=None):
        super().__init__("Лучше сидеть спереди", student)


all_prefers = [VisionPrefer(), DoNotSeatWithPrefer(), SeatNextToMalePrefer(), SeatNextToFemalePrefer(),
               SeatInBackPrefer(), SeatInMiddlePrefer(), SeatInFrontPrefer()]

prefers_dict = {
    "Зрение": VisionPrefer,
    "Нельзя сажать с этим учеником": DoNotSeatWithPrefer,
    "Нельзя сажать с ": DoNotSeatWithPrefer,
    "Лучше сидеть с мальчиком": SeatNextToMalePrefer,
    "Лучше сидеть с девочкой": SeatNextToFemalePrefer,
    "Лучше сидеть сзади": SeatInBackPrefer,
    "Лучше сидеть в середине": SeatInMiddlePrefer,
    "Лучше сидеть спереди": SeatInFrontPrefer,
}


preference_types = {
    cls.__name__: cls for cls in prefers_dict.values() if cls is not DoNotSeatWithPrefer
}


class PrefersList(list):
    def __init__(self, student, from_json=None):
        super().__init__()
        self.student = student

        if from_json is None or from_json == "":
            return

        entries = json.loads(from_json) if isinstance(from_json, str) else from_json
        if not isinstance(entries, list):
            raise ValueError("Неверный формат списка пожеланий")
        for entry in entries:
            if isinstance(entry, list) and len(entry) == 2 and entry[0] == "DoNotSeatWithPrefer":
                other_id = int(entry[1])
                if other_id not in self.excluded_ids():
                    self.append(DoNotSeatWithPrefer, other_id)
            elif isinstance(entry, str) and entry in preference_types:
                self.append(preference_types[entry])
            else:
                raise ValueError("Неизвестное пожелание в файле класса")

    def excluded_ids(self):
        return {
            prefer.other_student_id for prefer in self
            if isinstance(prefer, DoNotSeatWithPrefer)
        }

    def __repr__(self):
        return json.dumps(list(map(lambda prefer: prefer.serialize(), self)), ensure_ascii=True)

    def __str__(self):
        return self.__repr__()

    def __contains__(self, item):
        if super().__contains__(item):
            return True

        if isinstance(item, str):
            return any(prefer.text == item for prefer in self)

        if isinstance(item, type):
            return any(isinstance(prefer, item) for prefer in self)

        return False

    def append(self, item, arg=None):
        if arg is not None:
            super().append(item(self.student, arg))
        else:
            super().append(item(self.student))

    def remove(self, item, arg=None):
        if arg is not None:
            for indx, prefer in enumerate(self):
                if isinstance(prefer, item):
                    if prefer.other_student_id == arg:
                        self.pop(indx)
                        break
        elif super().__contains__(item):
            super().remove(item)

        elif isinstance(item, str):
            for indx, prefer in enumerate(self):
                if prefer.text == item:
                    self.pop(indx)
                    break
        elif isinstance(item, type):
            for indx, prefer in enumerate(self):
                if isinstance(prefer, item):
                    self.pop(indx)
                    break
