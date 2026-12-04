"""Интеграционные тесты API: регистрация тренировки через HTTP с сохранением в SQLite."""
ATHLETE = {"X-Athlete-Id": "1"}
REFERENCE = {
    "performed_at": "2026-11-30T18:30:00", "workout_type": "Силовая + кардио",
    "exercises": [{"exercise_id": 1, "sets": 3, "reps": 10, "weight_kg": 50},
                  {"exercise_id": 5, "minutes": 30, "distance_km": 5}],
}


def test_tc12_register_reference_workout(client):
    """TC-12. Основной поток сценария 1: 201, индекс 45.0, тренировка читается по id."""
    r = client.post("/workouts", json=REFERENCE, headers=ATHLETE)
    assert r.status_code == 201
    body = r.json()
    assert (body["load_index"], body["status"]) == (45.0, "saved")
    card = client.get(f"/workouts/{body['id']}", headers=ATHLETE).json()
    assert len(card["exercises"]) == 2


def test_tc13_rule_violation_not_saved(client):
    """TC-13. Ошибочная ветвь: вес 301 кг → 422 LOAD_RULE_VIOLATION R3, тренировка не сохраняется."""
    before = len(client.get("/workouts", headers=ATHLETE).json())
    bad = dict(REFERENCE, exercises=[{"exercise_id": 1, "sets": 3, "reps": 10, "weight_kg": 301}])
    r = client.post("/workouts", json=bad, headers=ATHLETE)
    assert r.status_code == 422
    assert r.json() | {"message": ""} == {"error": "LOAD_RULE_VIOLATION", "rule": "R3",
                                          "field": "exercises[0].weight_kg", "value": "301.0", "message": ""}
    assert len(client.get("/workouts", headers=ATHLETE).json()) == before


def test_tc14_no_user_401(client):
    """TC-14. Без заголовка X-Athlete-Id регистрация недоступна → 401."""
    assert client.post("/workouts", json=REFERENCE).status_code == 401


def test_tc15_future_date_rejected(client):
    """TC-15. Дата тренировки в будущем → 422 (О1, первичная проверка)."""
    future = dict(REFERENCE, performed_at="2099-01-01T10:00:00")
    assert client.post("/workouts", json=future, headers=ATHLETE).status_code == 422


def test_tc16_empty_exercises_format_error(client):
    """TC-16. Пустой список упражнений → 422 ошибка формата (pydantic), до подсчёта нагрузки."""
    r = client.post("/load/calculate", json={"exercises": []})
    assert r.status_code == 422
    assert r.json()["detail"][0]["loc"] == ["body", "exercises"]


def test_tc17_journal_filter_by_type(client):
    """TC-17. Журнал с фильтром по типу возвращает только тренировки этого типа (US-04, задел)."""
    cardio = {"performed_at": "2026-12-01T07:00:00", "workout_type": "Кардио",
              "exercises": [{"exercise_id": 6, "minutes": 40, "distance_km": 15}]}
    assert client.post("/workouts", json=cardio, headers=ATHLETE).status_code == 201
    rows = client.get("/workouts", params={"workout_type": "Кардио"}, headers=ATHLETE).json()
    assert rows and all(w["workout_type"] == "Кардио" for w in rows)


def test_tc21_cardio_300_registered_regression(client):
    """TC-21. Регрессия DEF-01: тренировка с кардио ровно 300 мин регистрируется через API (201)."""
    long = {"performed_at": "2026-12-03T06:00:00", "workout_type": "Кардио",
            "exercises": [{"exercise_id": 5, "minutes": 150, "distance_km": 25},
                          {"exercise_id": 6, "minutes": 150, "distance_km": 60}]}
    r = client.post("/workouts", json=long, headers=ATHLETE)
    assert r.status_code == 201
    assert (r.json()["minutes"], r.json()["load_index"]) == (300.0, 270.0)
