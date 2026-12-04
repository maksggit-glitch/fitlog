"""API прототипа «ТренерОнлайн» (FastAPI).

Компонент «API». Принимает запросы, вызывает модуль подсчёта нагрузки и хранилище,
переводит исключения в HTTP-ответы. Не содержит формул подсчёта.
"""
import os
from datetime import datetime
from typing import Optional

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse

from . import __version__
from .load_calc import LoadRuleViolation, UnknownExercise, calculate_load
from .schemas import LoadOut, LoadRequest, RuleError, WorkoutIn, WorkoutOut
from .storage import Storage

app = FastAPI(
    title="ТренерОнлайн (FitLog) API",
    version=__version__,
    description="Прототип: регистрация тренировки и подсчёт суммарной нагрузки (ФТ-01, ФТ-02 ред. 2).",
)
storage = Storage(os.environ.get("FITLOG_DB", "fitlog.db"))

ERRORS = {422: {"model": RuleError, "description": "Нарушено правило подсчёта нагрузки или упражнение не найдено"}}


def current_user(x_athlete_id: Optional[int]) -> int:
    # Заглушка вместо входа в систему: пользователь передаётся заголовком (T-02 — итерация 2).
    if x_athlete_id is None or not storage.user_exists(x_athlete_id):
        raise HTTPException(status_code=401, detail="Не указан пользователь (заголовок X-Athlete-Id)")
    return x_athlete_id


@app.exception_handler(LoadRuleViolation)
def on_rule_violation(request: Request, exc: LoadRuleViolation):
    return JSONResponse(status_code=422, content={
        "error": "LOAD_RULE_VIOLATION", "rule": exc.rule, "field": exc.field,
        "value": None if exc.value is None else str(exc.value), "message": exc.message})


@app.exception_handler(UnknownExercise)
def on_unknown_exercise(request: Request, exc: UnknownExercise):
    return JSONResponse(status_code=422, content={
        "error": "UNKNOWN_EXERCISE", "field": exc.field, "value": str(exc.exercise_id), "message": str(exc)})


@app.get("/exercises", summary="Справочник упражнений")
def list_exercises():
    return [e for e in storage.exercises().values() if e["active"]]


@app.post("/load/calculate", response_model=LoadOut, responses=ERRORS,
          summary="Подсчёт суммарной нагрузки (ключевой алгоритм)")
def load_calculate(body: LoadRequest):
    items = [e.model_dump() for e in body.exercises]
    return calculate_load(items, storage.exercises())


@app.post("/workouts", response_model=WorkoutOut, status_code=201, responses=ERRORS,
          summary="Регистрация тренировки с подсчётом нагрузки")
def create_workout(body: WorkoutIn, x_athlete_id: Optional[int] = Header(default=None)):
    user_id = current_user(x_athlete_id)
    if body.performed_at.replace(tzinfo=None) > datetime.now():
        raise HTTPException(status_code=422, detail="Дата тренировки не может быть в будущем")
    items = [e.model_dump() for e in body.exercises]
    try:
        load = calculate_load(items, storage.exercises())
    except LoadRuleViolation as exc:
        storage.log_violation(user_id, exc.rule, exc.field, exc.value)
        raise
    workout = {"performed_at": body.performed_at.isoformat(timespec="minutes"),
               "workout_type": body.workout_type, "exercises": items}
    wid = storage.save_workout(user_id, workout, load)
    return storage.get_workout(user_id, wid)


@app.get("/workouts", response_model=list[WorkoutOut], summary="Журнал тренировок с фильтрами")
def list_workouts(workout_type: Optional[str] = None, date_from: Optional[str] = None,
                  date_to: Optional[str] = None, x_athlete_id: Optional[int] = Header(default=None)):
    user_id = current_user(x_athlete_id)
    return storage.list_workouts(user_id, workout_type, date_from, date_to)


@app.get("/workouts/{workout_id}", summary="Карточка тренировки")
def get_workout(workout_id: int, x_athlete_id: Optional[int] = Header(default=None)):
    user_id = current_user(x_athlete_id)
    w = storage.get_workout(user_id, workout_id)
    if w is None:
        raise HTTPException(status_code=404, detail="Тренировка не найдена")
    return w
