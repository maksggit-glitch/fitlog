"""Модуль подсчёта суммарной нагрузки (правило ФТ-02, ред. 2, CR-01).

Компонент «Подсчёт нагрузки». Получает уже разобранные данные упражнений и справочник,
проверяет границы R1–R7 и возвращает показатели тренировки.
Не обращается к базе данных, не знает про HTTP и пользователей.
"""


class LoadRuleViolation(Exception):
    """Нарушение правила подсчёта нагрузки: номер правила, поле, значение."""

    def __init__(self, rule: str, field: str, value, message: str):
        super().__init__(message)
        self.rule, self.field, self.value, self.message = rule, field, value, message


class UnknownExercise(Exception):
    def __init__(self, field: str, exercise_id):
        super().__init__(f"Упражнение {exercise_id} не найдено в справочнике или неактивно")
        self.field, self.exercise_id = field, exercise_id


MAX_TOTAL_MINUTES = 300


def calculate_load(items: list, catalog: dict) -> dict:
    """Подсчёт тоннажа, времени, дистанции и индекса нагрузки тренировки (операции О2–О5)."""
    tonnage = minutes = distance = cardio_points = 0.0

    for i, e in enumerate(items):
        ex = catalog.get(e["exercise_id"])
        if ex is None or not ex["active"]:
            raise UnknownExercise(f"exercises[{i}].exercise_id", e["exercise_id"])

        if ex["kind"] == "strength":
            sets, reps, weight = e.get("sets"), e.get("reps"), e.get("weight_kg")
            if sets is None or not 1 <= sets <= 20:
                raise LoadRuleViolation("R1", f"exercises[{i}].sets", sets, "Подходов должно быть от 1 до 20")
            if reps is None or not 1 <= reps <= 100:
                raise LoadRuleViolation("R2", f"exercises[{i}].reps", reps, "Повторений должно быть от 1 до 100")
            if weight is None or not 0 <= weight <= 300:
                raise LoadRuleViolation("R3", f"exercises[{i}].weight_kg", weight, "Вес должен быть от 0 до 300 кг")
            tonnage += sets * reps * weight
        else:
            mins, dist = e.get("minutes"), e.get("distance_km") or 0
            if mins is None or not 1 <= mins <= 300:
                raise LoadRuleViolation("R4", f"exercises[{i}].minutes", mins, "Время упражнения должно быть от 1 до 300 мин")
            if not 0 <= dist <= 100:
                raise LoadRuleViolation("R5", f"exercises[{i}].distance_km", dist, "Дистанция должна быть от 0 до 100 км")
            minutes += mins
            distance += dist
            cardio_points += mins * ex["load_factor"]

    if minutes > MAX_TOTAL_MINUTES:  # R6 включительно: 300 мин допустимо (DEF-01)
        raise LoadRuleViolation("R6", "exercises", minutes,
                                "Суммарное время кардио за тренировку не должно превышать 300 мин")

    load_index = round(tonnage / 100 + cardio_points, 1)
    if load_index <= 0:
        raise LoadRuleViolation("R7", "exercises", load_index, "Тренировка не даёт нагрузки (индекс 0)")

    return {
        "tonnage_kg": round(tonnage, 1),
        "minutes": round(minutes, 1),
        "distance_km": round(distance, 2),
        "load_index": load_index,
    }
