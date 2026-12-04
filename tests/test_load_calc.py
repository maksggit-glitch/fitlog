"""Модульные тесты правила подсчёта суммарной нагрузки (ФТ-02 ред. 2, US-03, US-08).

Справочник: 1 жим лёжа, 4 подтягивания (силовые); 5 бег k=1.0, 6 велосипед k=0.8,
7 плавание k=1.2 (кардио); 8 гребля неактивна.
"""
import pytest

from app.load_calc import LoadRuleViolation, UnknownExercise, calculate_load


def strength(ex_id=1, sets=3, reps=10, weight=50):
    return {"exercise_id": ex_id, "sets": sets, "reps": reps, "weight_kg": weight}


def cardio(ex_id=5, minutes=30, distance=5):
    return {"exercise_id": ex_id, "minutes": minutes, "distance_km": distance}


def rule_of(items, catalog):
    with pytest.raises(LoadRuleViolation) as err:
        calculate_load(items, catalog)
    return err.value


# --- Функциональные (позитивные) -------------------------------------------------

def test_tc01_reference_mixed_workout(catalog):
    """TC-01. Эталон ФТ-02: жим 3×10×50 + бег 30 мин 5 км → 1500 кг, 30 мин, 5 км, индекс 45.0."""
    assert calculate_load([strength(), cardio()], catalog) == {
        "tonnage_kg": 1500.0, "minutes": 30.0, "distance_km": 5.0, "load_index": 45.0}


def test_tc02_strength_only(catalog):
    """TC-02. Только силовая: тоннаж 1500 кг, индекс 1500/100 = 15.0, время и дистанция 0."""
    r = calculate_load([strength()], catalog)
    assert (r["tonnage_kg"], r["minutes"], r["distance_km"], r["load_index"]) == (1500.0, 0, 0, 15.0)


def test_tc03_cardio_factor(catalog):
    """TC-03. Коэффициент кардио: плавание 20 мин × 1.2 = 24.0."""
    assert calculate_load([cardio(7, 20, 1)], catalog)["load_index"] == 24.0


# --- Граничные значения правила (R2, R3, R6, R7) -----------------------------------

def test_tc04_weight_300_accepted(catalog):
    """TC-04. Граница R3: вес ровно 300 кг принимается (1×1×300 → индекс 3.0)."""
    assert calculate_load([strength(sets=1, reps=1, weight=300)], catalog)["load_index"] == 3.0


def test_tc05_weight_301_rejected(catalog):
    """TC-05. Граница R3: вес 301 кг → LOAD_RULE_VIOLATION R3, поле exercises[0].weight_kg."""
    v = rule_of([strength(weight=301)], catalog)
    assert (v.rule, v.field) == ("R3", "exercises[0].weight_kg")


def test_tc06_reps_100_ok_101_rejected(catalog):
    """TC-06. Граница R2: 100 повторений принимаются, 101 отклоняется."""
    assert calculate_load([strength(sets=1, reps=100, weight=10)], catalog)["tonnage_kg"] == 1000.0
    assert rule_of([strength(reps=101)], catalog).rule == "R2"


def test_tc07_total_cardio_300_accepted(catalog):
    """TC-07. Граница R6 (включительно): бег 150 + велосипед 150 = 300 мин должно приниматься.

    По ФТ-02 ред. 2 «не более 300 мин»: 300 — допустимое значение. Индекс 150×1.0 + 150×0.8 = 270.0.
    """
    r = calculate_load([cardio(5, 150, 20), cardio(6, 150, 40)], catalog)
    assert (r["minutes"], r["load_index"]) == (300.0, 270.0)


def test_tc08_total_cardio_301_rejected(catalog):
    """TC-08. Граница R6: 150 + 151 = 301 мин → R6, поле exercises."""
    v = rule_of([cardio(5, 150, 20), cardio(6, 151, 40)], catalog)
    assert (v.rule, v.field, v.value) == ("R6", "exercises", 301)


def test_tc09_zero_load_rejected(catalog):
    """TC-09. Граница R7: подтягивания без отягощения (вес 0) дают индекс 0 → отказ R7."""
    assert rule_of([strength(ex_id=4, weight=0)], catalog).rule == "R7"


# --- Негативные --------------------------------------------------------------------

def test_tc10_sets_zero_rejected(catalog):
    """TC-10. R1: 0 подходов → отказ с указанием второго упражнения в списке."""
    v = rule_of([cardio(), strength(sets=0)], catalog)
    assert (v.rule, v.field) == ("R1", "exercises[1].sets")


def test_tc11_inactive_exercise(catalog):
    """TC-11. Неактивное упражнение справочника (гребля) → UnknownExercise, путь A2 сценария 1."""
    with pytest.raises(UnknownExercise) as err:
        calculate_load([cardio(8, 20, 4)], catalog)
    assert err.value.field == "exercises[0].exercise_id"


# --- Добавлено по ответу ИИ после проверки (docs/ai/analysis.md) ------------------

def test_tc18_distance_bounds_r5(catalog):
    """TC-18. Граница R5 (кейс ИИ № 9): 100 км принимается, 100,1 и −0,1 км → R5."""
    assert calculate_load([cardio(6, 200, 100)], catalog)["distance_km"] == 100.0
    assert rule_of([cardio(6, 200, 100.1)], catalog).rule == "R5"
    assert rule_of([cardio(5, 30, -0.1)], catalog).rule == "R5"


def test_tc19_single_cardio_minutes_r4(catalog):
    """TC-19. Граница R4 (кейс ИИ № 8): 0 и 301 мин одного упражнения → R4, поле minutes."""
    assert rule_of([cardio(5, 0, 0)], catalog).rule == "R4"
    v = rule_of([cardio(5, 301, 10)], catalog)
    assert (v.rule, v.field) == ("R4", "exercises[0].minutes")


def test_tc20_first_violation_wins(catalog):
    """TC-20. Несколько нарушений (кейс ИИ № 13): возвращается первое — R1 раньше R3."""
    assert rule_of([strength(sets=21, weight=301)], catalog).rule == "R1"


# --- После рефакторинга (v0.3.0): границы задаются конфигурацией -------------------

def test_tc22_limits_from_config(catalog):
    """TC-22. Граница веса берётся из LoadLimits: при пределе 250 кг вес 260 → R3 с новым текстом."""
    from app.load_rules import Bound, LoadLimits
    limits = LoadLimits(weight_kg=Bound("R3", 0, 250, "Вес должен быть", "кг"))
    with pytest.raises(LoadRuleViolation) as err:
        calculate_load([strength(weight=260)], catalog, limits)
    assert (err.value.rule, err.value.message) == ("R3", "Вес должен быть от 0 до 250 кг")
    assert calculate_load([strength(weight=260)], catalog)["tonnage_kg"] == 7800.0  # по умолчанию 300
