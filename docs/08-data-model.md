# Модель данных (ER)

![ER-модель](diagrams/fig_er.png)

Исходник: [diagrams/fig_er.drawio](diagrams/fig_er.drawio).

## Сущности

| Сущность | Назначение | Ключевые атрибуты |
|---|---|---|
| USER | Спортсмен, тренер или администратор; спортсмен ссылается на тренера через coach_id | id, name, role, coach_id |
| WORKOUT | Тренировка и подсчитанные показатели нагрузки | user_id, performed_at, workout_type, tonnage_kg, minutes, distance_km, load_index |
| WORKOUT_EXERCISE | Упражнение внутри тренировки с введёнными значениями | workout_id, exercise_id, sets, reps, weight_kg, minutes, distance_km |
| EXERCISE | Справочник упражнений | name, kind, load_factor, active |
| LOAD_RULE_VIOLATION | Журнал отказов по правилу подсчёта нагрузки | user_id, created_at, rule, field, value |

## Связи

- USER 1 : N WORKOUT — у спортсмена много тренировок.
- WORKOUT 1 : N WORKOUT_EXERCISE — в тренировке одно или несколько упражнений.
- EXERCISE 1 : N WORKOUT_EXERCISE — упражнение справочника используется во многих тренировках.
- USER 1 : N LOAD_RULE_VIOLATION — отказы привязаны к пользователю.
- USER (тренер) 1 : N USER (спортсмены) — через coach_id.

## Данные для основного сценария и ошибочной ветви

| Шаг сценария 1 | Основной поток | Ошибочная ветвь |
|---|---|---|
| Выбор упражнения | EXERCISE.id, kind, active = 1 | EXERCISE.active = 0 → UNKNOWN_EXERCISE (путь A2) |
| Ввод значений | WORKOUT_EXERCISE.sets, reps, weight_kg, minutes, distance_km | Значение вне R1–R5 → LOAD_RULE_VIOLATION (путь A4) |
| Подсчёт | EXERCISE.load_factor, суммы по упражнениям | Кардио больше 300 мин (R6) или индекс 0 (R7) |
| Сохранение | WORKOUT с tonnage_kg, minutes, distance_km, load_index | Тренировка не сохраняется, пишется LOAD_RULE_VIOLATION (rule, field, value) |
| Ответ | Карточка WORKOUT + WORKOUT_EXERCISE | JSON-ошибка с rule, field, message |
