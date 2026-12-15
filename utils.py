from PyQt5.QtWidgets import QApplication


def get_pos(x_size, y_size, x_offset=0, y_offset=0):
    screen = QApplication.primaryScreen().availableGeometry()
    width = min(x_size, max(1, screen.width() - 32))
    height = min(y_size, max(1, screen.height() - 72))
    left = screen.left() + (screen.width() - width) // 2 + x_offset
    top = screen.top() + (screen.height() - height) // 2 + y_offset
    return left, max(screen.top() + 32, top), width, height


def validated_name(text, students, current=None):
    name = " ".join(text.split())
    if not name or not all(part.isalpha() for word in name.split() for part in word.split("-")):
        raise ValueError("Введите имя и фамилию. Можно использовать буквы, пробелы и дефис.")
    if any(other is not current and other.name.casefold() == name.casefold() for other in students):
        raise ValueError("Ученик с таким именем уже есть в списке.")
    return name


def get_surname(std):
    return std.name.casefold().replace("ё", "е")


DEMO_CLASS_JSONL = r"""{"name":"Волкова Алиса","sex":"Девочка","_id":0,"friends":[4],"prefers":"[\"VisionPrefer\",\"SeatNextToFemalePrefer\"]"}
{"name":"Громов Артём","sex":"Мальчик","_id":1,"friends":[5],"prefers":"[\"SeatInBackPrefer\",[\"DoNotSeatWithPrefer\",9]]"}
{"name":"Зайцева Ева","sex":"Девочка","_id":2,"friends":[6],"prefers":"[\"SeatInMiddlePrefer\"]"}
{"name":"Крылов Максим","sex":"Мальчик","_id":3,"friends":[7],"prefers":"[\"SeatInFrontPrefer\"]"}
{"name":"Лебедева Софья","sex":"Девочка","_id":4,"friends":[0],"prefers":"[\"VisionPrefer\",[\"DoNotSeatWithPrefer\",18]]"}
{"name":"Морозов Матвей","sex":"Мальчик","_id":5,"friends":[1],"prefers":"[\"SeatInBackPrefer\",\"SeatNextToMalePrefer\"]"}
{"name":"Никитина Дарья","sex":"Девочка","_id":6,"friends":[2],"prefers":"[\"SeatInMiddlePrefer\",[\"DoNotSeatWithPrefer\",12]]"}
{"name":"Орлов Даниил","sex":"Мальчик","_id":7,"friends":[3],"prefers":"[]"}
{"name":"Павлова Полина","sex":"Девочка","_id":8,"friends":[10],"prefers":"[\"SeatInFrontPrefer\"]"}
{"name":"Романов Иван","sex":"Мальчик","_id":9,"friends":[13],"prefers":"[\"SeatInBackPrefer\",[\"DoNotSeatWithPrefer\",1]]"}
{"name":"Соколова Варвара","sex":"Девочка","_id":10,"friends":[8],"prefers":"[\"SeatNextToFemalePrefer\"]"}
{"name":"Тихонов Кирилл","sex":"Мальчик","_id":11,"friends":[17],"prefers":"[\"VisionPrefer\"]"}
{"name":"Ушакова Анна","sex":"Девочка","_id":12,"friends":[14],"prefers":"[\"SeatInMiddlePrefer\",[\"DoNotSeatWithPrefer\",6]]"}
{"name":"Фёдоров Тимофей","sex":"Мальчик","_id":13,"friends":[9],"prefers":"[\"SeatNextToMalePrefer\"]"}
{"name":"Харитонова Мария","sex":"Девочка","_id":14,"friends":[12],"prefers":"[]"}
{"name":"Цветков Егор","sex":"Мальчик","_id":15,"friends":[],"prefers":"[\"SeatInMiddlePrefer\",[\"DoNotSeatWithPrefer\",25]]"}
{"name":"Чернова Виктория","sex":"Девочка","_id":16,"friends":[20],"prefers":"[\"SeatInBackPrefer\"]"}
{"name":"Шестаков Михаил","sex":"Мальчик","_id":17,"friends":[11],"prefers":"[\"VisionPrefer\"]"}
{"name":"Щербакова Ксения","sex":"Девочка","_id":18,"friends":[26],"prefers":"[\"SeatInFrontPrefer\",[\"DoNotSeatWithPrefer\",4]]"}
{"name":"Яковлев Илья","sex":"Мальчик","_id":19,"friends":[23],"prefers":"[]"}
{"name":"Беляева Милана","sex":"Девочка","_id":20,"friends":[16],"prefers":"[\"SeatInBackPrefer\"]"}
{"name":"Васильев Никита","sex":"Мальчик","_id":21,"friends":[25],"prefers":"[\"SeatInFrontPrefer\",[\"DoNotSeatWithPrefer\",27]]"}
{"name":"Давыдова Алина","sex":"Девочка","_id":22,"friends":[24],"prefers":"[\"SeatInMiddlePrefer\"]"}
{"name":"Ершов Александр","sex":"Мальчик","_id":23,"friends":[19],"prefers":"[]"}
{"name":"Козлова Вероника","sex":"Девочка","_id":24,"friends":[22],"prefers":"[]"}
{"name":"Лазарев Андрей","sex":"Мальчик","_id":25,"friends":[21],"prefers":"[\"SeatInMiddlePrefer\",[\"DoNotSeatWithPrefer\",15]]"}
{"name":"Макарова Диана","sex":"Девочка","_id":26,"friends":[18],"prefers":"[\"SeatNextToFemalePrefer\"]"}
{"name":"Новиков Роман","sex":"Мальчик","_id":27,"friends":[],"prefers":"[\"SeatInBackPrefer\",[\"DoNotSeatWithPrefer\",21]]"}
"""
