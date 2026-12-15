from __future__ import annotations

import math
import random
from dataclasses import dataclass
from itertools import combinations

from Prefers import (
    SeatInBackPrefer,
    SeatInFrontPrefer,
    SeatInMiddlePrefer,
    VisionPrefer,
)
from Student import neighboring_desks


@dataclass(frozen=True)
class Seat:
    row: int
    line: int
    index: int


class Sorter:
    def __init__(self, rows, lines, students):
        if not isinstance(rows, int) or rows <= 0:
            raise ValueError("rows must be a positive integer")
        if not isinstance(lines, int) or lines <= 0:
            raise ValueError("lines must be a positive integer")

        self.rows = rows
        self.lines = lines
        self.students = list(students)
        self.students_list = self.students

        capacity = rows * lines * 2
        if len(self.students) > capacity:
            raise ValueError(
                f"Невозможно рассадить {len(self.students)} учеников: "
                f"в классе только {capacity} мест"
            )

        self._seats = tuple(
            Seat(row, line, index)
            for row in range(self.rows)
            for line in range(self.lines)
            for index in range(2)
        )
        self._affected_seats = {}
        for row in range(rows):
            for line in range(lines):
                desks = [(row, line), *neighboring_desks(rows, lines, row, line)]
                self._affected_seats[row, line] = {
                    Seat(near_row, near_line, index)
                    for near_row, near_line in desks
                    for index in range(2)
                }

    @staticmethod
    def _empty_slot():
        return [0, "-"]

    def _empty_classroom(self):
        return [
            [[self._empty_slot(), self._empty_slot()] for _ in range(self.lines)]
            for _ in range(self.rows)
        ]

    @staticmethod
    def _slot(classroom, seat):
        return classroom[seat.row][seat.line][seat.index]

    @staticmethod
    def _student_from_slot(slot):
        student = slot[1]
        return None if student == "-" else student

    def _score_placement(self, classroom, student, seat):
        score = student.seat(classroom, seat.line, seat.row, seat.index)
        return score + self._default_front_bonus(classroom, student, seat)

    @staticmethod
    def _has_position_preference(student):
        position_preferences = (
            VisionPrefer,
            SeatInFrontPrefer,
            SeatInBackPrefer,
            SeatInMiddlePrefer,
        )
        return any(
            isinstance(preference, position_preferences)
            for preference in getattr(student, "prefers", ())
        )

    @staticmethod
    def _are_friends(student, other_student):
        return student.is_friend(other_student) or other_student.is_friend(student)

    def _friend_at_desk(self, classroom, student, seat):
        mate_seat = Seat(seat.row, seat.line, 1 - seat.index)
        mate = self._student_from_slot(self._slot(classroom, mate_seat))
        return mate is not None and self._are_friends(student, mate)

    def _default_front_bonus(self, classroom, student, seat):
        if self._has_position_preference(student):
            return 0

        if self._friend_at_desk(classroom, student, seat):
            return -self.lines

        return self.lines - seat.line

    @classmethod
    def _student_priority(cls, student):
        preferences = getattr(student, "prefers", ())
        if any(isinstance(preference, SeatInBackPrefer) for preference in preferences):
            return 0
        if any(
            isinstance(preference, (VisionPrefer, SeatInFrontPrefer))
            for preference in preferences
        ):
            return 1
        if any(isinstance(preference, SeatInMiddlePrefer) for preference in preferences):
            return 2
        return 3

    def init_seating(self, cancelled=None):
        classroom = self._empty_classroom()
        if not self.students:
            return classroom

        students = sorted(self.students, key=self._student_priority)
        free_seats = list(self._seats)

        for student in students:
            if cancelled and cancelled():
                return None
            best_seat = free_seats[0]
            best_score = -math.inf
            for seat in free_seats:
                score = self._score_placement(classroom, student, seat)
                if score > best_score:
                    best_seat = seat
                    best_score = score

            self._slot(classroom, best_seat)[:] = [best_score, student]
            free_seats.remove(best_seat)

        return classroom

    def _total_score(self, classroom):
        total = 0
        for seat in self._seats:
            slot = self._slot(classroom, seat)
            student = self._student_from_slot(slot)
            score = (
                0 if student is None else self._score_placement(classroom, student, seat)
            )
            slot[0] = score
            total += score

        return total

    @staticmethod
    def _copy_classroom(classroom):
        return [
            [[slot.copy() for slot in desk] for desk in row]
            for row in classroom
        ]

    def _apply_swap(self, classroom, first, second):
        first_slot = self._slot(classroom, first)
        second_slot = self._slot(classroom, second)
        first_slot[:], second_slot[:] = second_slot.copy(), first_slot.copy()

    def _evaluate_swap(self, classroom, first, second):
        if self._slot(classroom, first)[1] == self._slot(classroom, second)[1] == "-":
            return 0, ()

        affected = self._affected_seats[first.row, first.line] | self._affected_seats[
            second.row, second.line
        ]
        delta = 0
        updates = []
        self._apply_swap(classroom, first, second)
        try:
            for seat in affected:
                slot = self._slot(classroom, seat)
                student = self._student_from_slot(slot)
                if student is None:
                    continue
                score = self._score_placement(classroom, student, seat)
                if score != slot[0]:
                    delta += score - slot[0]
                    updates.append((slot, score))
        finally:
            self._apply_swap(classroom, first, second)

        return delta, updates

    def _commit_swap(self, classroom, first, second, updates):
        self._apply_swap(classroom, first, second)
        for slot, score in updates:
            slot[0] = score

    def _improve_seating(self, classroom, score, budget, remember, cancelled):
        while budget > 0:
            best_delta = 0
            best_swap = None
            for first, second in combinations(self._seats, 2):
                if budget == 0:
                    break
                if cancelled and cancelled():
                    return score
                if self._slot(classroom, first)[1] == self._slot(classroom, second)[1] == "-":
                    continue
                budget -= 1
                delta, updates = self._evaluate_swap(classroom, first, second)
                if delta > best_delta:
                    best_delta = delta
                    best_swap = (first, second, updates)

            if best_swap is None:
                break
            self._commit_swap(classroom, *best_swap)
            score += best_delta
            remember(classroom, score)

        return score

    @staticmethod
    def _validate_sort_options(
        max_depth, initial_temp, cooling_rate, min_temp, stall_limit
    ):
        if max_depth < 0:
            raise ValueError("max_depth must be non-negative")
        if initial_temp <= 0:
            raise ValueError("initial_temp must be positive")
        if not 0 < cooling_rate <= 1:
            raise ValueError("cooling_rate must be in the interval (0, 1]")
        if min_temp < 0:
            raise ValueError("min_temp must be non-negative")
        if stall_limit < 0:
            raise ValueError("stall_limit must be non-negative")

    @staticmethod
    def _seating_signature(classroom):
        return tuple(
            id(slot[1]) if slot[1] != "-" else None
            for row in classroom
            for desk in row
            for slot in desk
        )

    def sort_variants(
        self,
        max_depth=100000,
        initial_temp=100.0,
        cooling_rate=0.995,
        min_temp=0.01,
        stall_limit=2000,
        top_n=3,
        progress_callback=None,
        cancelled=None,
    ):
        self._validate_sort_options(
            max_depth, initial_temp, cooling_rate, min_temp, stall_limit
        )
        if not isinstance(top_n, int) or top_n <= 0:
            raise ValueError("top_n must be a positive integer")

        seating = self.init_seating(cancelled)
        if seating is None:
            return []
        current_score = self._total_score(seating)
        archive = {}

        def remember(candidate, score):
            worst_signature = None
            if len(archive) >= top_n:
                worst_signature = min(archive, key=lambda key: archive[key][0])
                if score <= archive[worst_signature][0]:
                    return
            signature = self._seating_signature(candidate)
            if signature in archive:
                return
            if worst_signature is not None:
                del archive[worst_signature]
            archive[signature] = (score, self._copy_classroom(candidate))

        remember(seating, current_score)
        if progress_callback is not None:
            progress_callback(0, current_score)

        if len(self.students) < 2 or max_depth == 0:
            if progress_callback is not None:
                progress_callback(100, current_score)
            return [seating]

        best_score = current_score

        temperature = initial_temp
        stall = 0
        steps = 0
        expected_steps = max_depth
        if 0 < min_temp < initial_temp < math.inf and cooling_rate < 1:
            cooling_steps = (
                (math.log(min_temp) - math.log(initial_temp)) / math.log(cooling_rate)
            )
            expected_steps = min(max_depth, max(1, math.ceil(cooling_steps)))
        progress_step = max(1, expected_steps // 90)

        for step in range(max_depth):
            if cancelled and cancelled():
                return []
            if temperature <= min_temp or stall >= stall_limit:
                break

            first, second = random.sample(self._seats, 2)
            delta, updates = self._evaluate_swap(seating, first, second)

            accept = delta >= 0
            if not accept:
                acceptance_probability = math.exp(delta / temperature)
                accept = random.random() < acceptance_probability

            if accept:
                self._commit_swap(seating, first, second, updates)
                current_score += delta
                remember(seating, current_score)

                if current_score > best_score:
                    best_score = current_score
                    stall = 0
                else:
                    stall += 1
            else:
                stall += 1

            temperature *= cooling_rate
            steps = step + 1

            if progress_callback is not None and (
                steps % progress_step == 0 or steps == expected_steps
            ):
                progress_callback(
                    min(89, steps * 90 // expected_steps), best_score
                )

        if 0 < steps < max_depth:
            if progress_callback is not None:
                progress_callback(90, best_score)
            _, best_seating = max(archive.values(), key=lambda item: item[0])
            best_score = self._improve_seating(
                self._copy_classroom(best_seating), best_score, max_depth - steps, remember, cancelled
            )

        if cancelled and cancelled():
            return []

        variants = [item[1] for item in sorted(
            archive.values(), key=lambda item: item[0], reverse=True
        )]
        if progress_callback is not None:
            progress_callback(100, best_score)
        return variants

    def sort(
        self,
        max_depth=100000,
        initial_temp=100.0,
        cooling_rate=0.995,
        min_temp=0.01,
        stall_limit=2000,
    ):
        return self.sort_variants(
            max_depth=max_depth,
            initial_temp=initial_temp,
            cooling_rate=cooling_rate,
            min_temp=min_temp,
            stall_limit=stall_limit,
            top_n=1,
        )[0]
