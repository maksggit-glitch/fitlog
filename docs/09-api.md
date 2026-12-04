# Контракт API прототипа

Базовый адрес при локальном запуске: `http://127.0.0.1:8000`. Интерактивная документация OpenAPI: `/docs`.

| № | Метод и путь | Назначение | Вход | Успех | Ошибки |
|---|---|---|---|---|---|
| 1 | POST /load/calculate | Подсчёт суммарной нагрузки без сохранения (ключевой алгоритм) | `{"exercises": [...]}` | 200, тоннаж, время, дистанция, индекс | 422 LOAD_RULE_VIOLATION (R1–R7), 422 UNKNOWN_EXERCISE, 422 формат |
| 2 | POST /workouts | Регистрация тренировки с подсчётом нагрузки | Заголовок X-Athlete-Id; дата, тип, упражнения | 201, карточка тренировки | 401 нет пользователя, 422 LOAD_RULE_VIOLATION, 422 дата в будущем |
| 3 | GET /workouts | Журнал тренировок с фильтрами | X-Athlete-Id; workout_type, date_from, date_to | 200, список | 401 |
| 4 | GET /workouts/{id} | Карточка тренировки с упражнениями | X-Athlete-Id | 200 | 401, 404 |
| 5 | GET /exercises | Активные упражнения справочника | — | 200, список | — |

## Формат ошибки правила подсчёта

```json
{
  "error": "LOAD_RULE_VIOLATION",
  "rule": "R3",
  "field": "exercises[0].weight_kg",
  "value": "301.0",
  "message": "Вес должен быть от 0 до 300 кг"
}
```

## Пример успешного подсчёта

Запрос `POST /load/calculate`:

```json
{"exercises": [
  {"exercise_id": 1, "sets": 3, "reps": 10, "weight_kg": 50},
  {"exercise_id": 5, "minutes": 30, "distance_km": 5}
]}
```

Ответ 200:

```json
{"tonnage_kg": 1500.0, "minutes": 30.0, "distance_km": 5.0, "load_index": 45.0}
```
