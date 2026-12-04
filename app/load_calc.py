"""Модуль подсчёта суммарной нагрузки (правило ФТ-02, ред. 2, CR-01).

Компонент «Подсчёт нагрузки». Получает уже разобранные данные упражнений и справочник,
проверяет границы R1–R7 и возвращает показатели тренировки.
Не обращается к базе данных, не знает про HTTP и пользователей.

После рефакторинга (v0.3.0) границы лежат в app/load_rules.py (LoadLimits),
а расчёт по видам упражнений — в стратегиях StrengthLoad и CardioLoad.
"""
from .load_rules import DEFAULT_LIMITS, KIND_STRATEGIES, LoadLimits, LoadRuleViolation, Totals

__all__ = ["calculate_load", "LoadRuleViolation", "UnknownExercise", "LoadLimits"]


class UnknownExercise(Exception):
    def __init__(self, field: str, exercise_id):
        super().__init__(f"Упражнение {exercise_id} не найдено в справочнике или неактивно")
        self.field, self.exercise_id = field, exercise_id


def calculate_load(items: list, catalog: dict, limits: LoadLimits = DEFAULT_LIMITS) -> dict:
    """Подсчёт тоннажа, времени, дистанции и индекса нагрузки тренировки (операции О2–О5)."""
    acc = Totals()
    for i, item in enumerate(items):
        ex = catalog.get(item["exercise_id"])                      # О2
        if ex is None or not ex["active"]:
            raise UnknownExercise(f"exercises[{i}].exercise_id", item["exercise_id"])
        KIND_STRATEGIES[ex["kind"]].apply(item, ex, i, limits, acc)   # О2а, О3, О4

    if acc.minutes > limits.max_total_minutes:                      # R6
        raise LoadRuleViolation("R6", "exercises", acc.minutes,
                                f"Суммарное время кардио за тренировку не должно превышать "
                                f"{limits.max_total_minutes:g} мин")

    load_index = round(acc.tonnage / limits.tonnage_divider + acc.cardio_points, 1)   # О5
    if load_index <= 0:                                             # R7
        raise LoadRuleViolation("R7", "exercises", load_index, "Тренировка не даёт нагрузки (индекс 0)")

    return {
        "tonnage_kg": round(acc.tonnage, 1),
        "minutes": round(acc.minutes, 1),
        "distance_km": round(acc.distance, 2),
        "load_index": load_index,
    }
