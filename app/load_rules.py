"""Конфигурация правила подсчёта нагрузки (ФТ-02 ред. 2) и стратегии видов упражнений.

Все числовые границы R1–R7 собраны в LoadLimits. Изменение требования вида
«поднять предел веса до 350 кг» — правка одного значения, а не поиск по коду.
Новый вид упражнения добавляется новой стратегией и строкой в KIND_STRATEGIES.
"""
from dataclasses import dataclass


class LoadRuleViolation(Exception):
    """Нарушение правила подсчёта нагрузки: номер правила, поле, значение."""

    def __init__(self, rule: str, field: str, value, message: str):
        super().__init__(message)
        self.rule, self.field, self.value, self.message = rule, field, value, message


@dataclass(frozen=True)
class Bound:
    rule: str
    lo: float
    hi: float
    text: str          # «Вес должен быть», «Подходов должно быть»
    unit: str = ""

    def check(self, field: str, value):
        if value is None or not self.lo <= value <= self.hi:
            unit = f" {self.unit}" if self.unit else ""
            raise LoadRuleViolation(self.rule, field, value,
                                    f"{self.text} от {self.lo:g} до {self.hi:g}{unit}")


@dataclass(frozen=True)
class LoadLimits:
    """Границы правила ФТ-02 ред. 2 (CR-01). Значения по умолчанию — из docs/01-requirements.md."""
    sets: Bound = Bound("R1", 1, 20, "Подходов должно быть")
    reps: Bound = Bound("R2", 1, 100, "Повторений должно быть")
    weight_kg: Bound = Bound("R3", 0, 300, "Вес должен быть", "кг")
    minutes: Bound = Bound("R4", 1, 300, "Время упражнения должно быть", "мин")
    distance_km: Bound = Bound("R5", 0, 100, "Дистанция должна быть", "км")
    max_total_minutes: float = 300          # R6, включительно (DEF-01)
    tonnage_divider: float = 100            # вклад силовых: тоннаж / 100


DEFAULT_LIMITS = LoadLimits()


@dataclass
class Totals:
    tonnage: float = 0.0
    minutes: float = 0.0
    distance: float = 0.0
    cardio_points: float = 0.0


class StrengthLoad:
    """Силовое упражнение: R1–R3, вклад — подходы × повторения × вес."""

    def apply(self, item: dict, ex: dict, i: int, limits: LoadLimits, acc: Totals):
        for name in ("sets", "reps", "weight_kg"):
            getattr(limits, name).check(f"exercises[{i}].{name}", item.get(name))
        acc.tonnage += item["sets"] * item["reps"] * item["weight_kg"]


class CardioLoad:
    """Кардио: R4–R5, вклад — минуты × коэффициент упражнения."""

    def apply(self, item: dict, ex: dict, i: int, limits: LoadLimits, acc: Totals):
        mins, dist = item.get("minutes"), item.get("distance_km") or 0
        limits.minutes.check(f"exercises[{i}].minutes", mins)
        limits.distance_km.check(f"exercises[{i}].distance_km", dist)
        acc.minutes += mins
        acc.distance += dist
        acc.cardio_points += mins * ex["load_factor"]


KIND_STRATEGIES = {"strength": StrengthLoad(), "cardio": CardioLoad()}
