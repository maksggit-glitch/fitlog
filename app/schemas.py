"""Схемы данных API (pydantic). Проверка формата: обязательные поля и типы (US-02)."""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class ExerciseIn(BaseModel):
    exercise_id: int
    sets: Optional[int] = None
    reps: Optional[int] = None
    weight_kg: Optional[float] = None
    minutes: Optional[float] = None
    distance_km: Optional[float] = None


class LoadRequest(BaseModel):
    exercises: list[ExerciseIn] = Field(min_length=1)


class WorkoutIn(LoadRequest):
    performed_at: datetime
    workout_type: str = Field(min_length=1, max_length=40)


class LoadOut(BaseModel):
    tonnage_kg: float
    minutes: float
    distance_km: float
    load_index: float


class WorkoutOut(LoadOut):
    id: int
    performed_at: str
    workout_type: str
    status: str


class RuleError(BaseModel):
    error: str
    rule: Optional[str] = None
    field: str
    value: Optional[str] = None
    message: str
