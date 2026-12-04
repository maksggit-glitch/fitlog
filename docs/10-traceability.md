# Трассировка артефактов

## Шаги прототипа и алгоритм ключевой функции

Шаги сценария 1 и операции О1–О7 из [05-algorithm.md](05-algorithm.md) сопоставлены с кодом прототипа.

| Шаг сценария 1 | Операция алгоритма | Код прототипа | Результат или ошибка |
|---|---|---|---|
| 2–4. Ввод даты, типа, упражнений | О1. Приём и первичная проверка | `app/schemas.py` (WorkoutIn, ExerciseIn), проверка даты в `create_workout()` | 422 с `detail` у поля; дата в будущем — 422 |
| 3. Выбор упражнения | О2. Проверка по справочнику | `calculate_load()`: `catalog.get()` и признак `active` | UNKNOWN_EXERCISE, путь A2 |
| 6. Проверка значений | О2а. Границы R1–R5 | `calculate_load()`: проверки по видам упражнений | LOAD_RULE_VIOLATION R1–R5, путь A4 |
| 6. Подсчёт | О3. Показатели упражнения | `calculate_load()`: `sets * reps * weight`, `mins * load_factor` | — |
| 6. Подсчёт | О4. Суммирование, граница R6 | `calculate_load()`: суммы `tonnage`, `minutes`, `distance`; проверка `MAX_TOTAL_MINUTES` | LOAD_RULE_VIOLATION R6 |
| 6. Подсчёт | О5. Индекс, граница R7 | `calculate_load()`: `tonnage / 100 + cardio_points` | LOAD_RULE_VIOLATION R7 |
| 6. Сохранение | О6. Сохранение тренировки | `Storage.save_workout()`; при отказе `Storage.log_violation()` | id тренировки или запись в журнале отказов |
| 7. Карточка | О7. Ответ пользователю | `create_workout()` → `Storage.get_workout()`; обработчики `on_rule_violation()`, `on_unknown_exercise()` | 201 с карточкой или 422 JSON |

## Сквозная таблица соответствия

| Требование | Элемент backlog | Шаг сценария 1 | Операция | API | Модуль, функция | Данные (ER) | Тест-кейсы |
|---|---|---|---|---|---|---|---|
| ФТ-01 | US-01 | 2–5, 7 | О1, О6, О7 | POST /workouts, GET /workouts/{id} | main.create_workout, storage.save_workout | WORKOUT, WORKOUT_EXERCISE | TC-12 |
| ФТ-01 | US-02 | A1 | О1 | POST /workouts, POST /load/calculate | schemas.WorkoutIn | — | TC-15, TC-16 |
| ФТ-02 ред. 2 | US-03 | 6 | О3–О5 | POST /load/calculate | load_calc.calculate_load | EXERCISE.load_factor | TC-01, TC-02, TC-03 |
| ФТ-02 ред. 2, R1–R7 | US-08 | 6, A4 | О2а, О4, О5 | POST /load/calculate, POST /workouts | load_calc.calculate_load, LoadRuleViolation | LOAD_RULE_VIOLATION | TC-04 – TC-10, TC-13, TC-18 – TC-21 |
| ФТ-08 | US-07 (задел) | 3, A2 | О2 | POST /load/calculate | load_calc.UnknownExercise | EXERCISE.active | TC-11 |
| ФТ-04 | US-04 (задел) | — | — | GET /workouts | storage.list_workouts | WORKOUT | TC-17 |
| НФТ-02 | T-02 (заглушка) | предусловие | — | заголовок X-Athlete-Id | main.current_user | USER | TC-14 |
| — | T-01, D-01 | — | — | — | README.md, requirements.txt, pytest.ini | — | прогон pytest |

Описание тест-кейсов — в [12-tests.md](12-tests.md).
