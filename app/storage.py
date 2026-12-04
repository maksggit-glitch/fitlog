"""Слой хранения (SQLite): схема, справочник упражнений, тренировки, журнал отказов.

Компонент «Хранение». Не считает нагрузку и не проверяет правила, только сохраняет и выдаёт данные.
"""
import sqlite3
from datetime import datetime

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id        INTEGER PRIMARY KEY,
    name      TEXT NOT NULL,
    role      TEXT NOT NULL CHECK (role IN ('athlete', 'coach', 'admin')),
    coach_id  INTEGER REFERENCES users(id)
);
CREATE TABLE IF NOT EXISTS exercises (
    id           INTEGER PRIMARY KEY,
    name         TEXT NOT NULL UNIQUE,
    kind         TEXT NOT NULL CHECK (kind IN ('strength', 'cardio')),
    load_factor  REAL NOT NULL DEFAULT 0,
    active       INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS workouts (
    id            INTEGER PRIMARY KEY,
    user_id       INTEGER NOT NULL REFERENCES users(id),
    performed_at  TEXT NOT NULL,
    workout_type  TEXT NOT NULL,
    status        TEXT NOT NULL DEFAULT 'saved',
    tonnage_kg    REAL NOT NULL,
    minutes       REAL NOT NULL,
    distance_km   REAL NOT NULL,
    load_index    REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS workout_exercises (
    id           INTEGER PRIMARY KEY,
    workout_id   INTEGER NOT NULL REFERENCES workouts(id),
    exercise_id  INTEGER NOT NULL REFERENCES exercises(id),
    sets         INTEGER,
    reps         INTEGER,
    weight_kg    REAL,
    minutes      REAL,
    distance_km  REAL
);
CREATE TABLE IF NOT EXISTS load_rule_violations (
    id          INTEGER PRIMARY KEY,
    user_id     INTEGER NOT NULL REFERENCES users(id),
    created_at  TEXT NOT NULL,
    rule        TEXT NOT NULL,
    field       TEXT NOT NULL,
    value       TEXT
);
"""

SEED_USERS = [
    (1, "Максим", "athlete", 2),
    (2, "Тренер Анна", "coach", None),
    (3, "Администратор", "admin", None),
]

SEED_EXERCISES = [
    (1, "Жим лёжа", "strength", 0, 1),
    (2, "Приседания со штангой", "strength", 0, 1),
    (3, "Становая тяга", "strength", 0, 1),
    (4, "Подтягивания", "strength", 0, 1),
    (5, "Бег", "cardio", 1.0, 1),
    (6, "Велосипед", "cardio", 0.8, 1),
    (7, "Плавание", "cardio", 1.2, 1),
    (8, "Гребля (снят с учёта)", "cardio", 1.1, 0),
]


class Storage:
    def __init__(self, path: str = "fitlog.db"):
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)
        if not self.conn.execute("SELECT 1 FROM users").fetchone():
            self.conn.executemany("INSERT INTO users VALUES (?,?,?,?)", SEED_USERS)
            self.conn.executemany("INSERT INTO exercises VALUES (?,?,?,?,?)", SEED_EXERCISES)
            self.conn.commit()

    def exercises(self) -> dict:
        rows = self.conn.execute("SELECT * FROM exercises ORDER BY id").fetchall()
        return {r["id"]: dict(r) for r in rows}

    def user_exists(self, user_id: int) -> bool:
        return self.conn.execute("SELECT 1 FROM users WHERE id=?", (user_id,)).fetchone() is not None

    def save_workout(self, user_id: int, workout: dict, load: dict) -> int:
        cur = self.conn.execute(
            "INSERT INTO workouts (user_id, performed_at, workout_type, tonnage_kg, minutes, distance_km, load_index)"
            " VALUES (?,?,?,?,?,?,?)",
            (user_id, workout["performed_at"], workout["workout_type"],
             load["tonnage_kg"], load["minutes"], load["distance_km"], load["load_index"]),
        )
        wid = cur.lastrowid
        for e in workout["exercises"]:
            self.conn.execute(
                "INSERT INTO workout_exercises (workout_id, exercise_id, sets, reps, weight_kg, minutes, distance_km)"
                " VALUES (?,?,?,?,?,?,?)",
                (wid, e["exercise_id"], e.get("sets"), e.get("reps"), e.get("weight_kg"),
                 e.get("minutes"), e.get("distance_km")),
            )
        self.conn.commit()
        return wid

    def log_violation(self, user_id: int, rule: str, field: str, value) -> None:
        self.conn.execute(
            "INSERT INTO load_rule_violations (user_id, created_at, rule, field, value) VALUES (?,?,?,?,?)",
            (user_id, datetime.now().isoformat(timespec="seconds"), rule, field, str(value)),
        )
        self.conn.commit()

    def list_workouts(self, user_id: int, workout_type=None, date_from=None, date_to=None) -> list:
        sql, args = "SELECT * FROM workouts WHERE user_id=?", [user_id]
        if workout_type:
            sql += " AND workout_type=?"
            args.append(workout_type)
        if date_from:
            sql += " AND performed_at>=?"
            args.append(date_from)
        if date_to:
            sql += " AND performed_at<=?"
            args.append(date_to + "T23:59:59")
        return [dict(r) for r in self.conn.execute(sql + " ORDER BY performed_at DESC", args)]

    def get_workout(self, user_id: int, workout_id: int):
        w = self.conn.execute("SELECT * FROM workouts WHERE id=? AND user_id=?", (workout_id, user_id)).fetchone()
        if not w:
            return None
        items = self.conn.execute(
            "SELECT we.*, e.name FROM workout_exercises we JOIN exercises e ON e.id=we.exercise_id"
            " WHERE workout_id=?", (workout_id,)).fetchall()
        return {**dict(w), "exercises": [dict(i) for i in items]}
