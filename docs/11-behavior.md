# Поведение ключевого сценария и уточнённая архитектура

## UML-диаграмма последовательности «Регистрация тренировки»

![Sequence](diagrams/fig_seq.png)

Исходник: [diagrams/fig_seq.drawio](diagrams/fig_seq.drawio).

Пояснение к диаграмме:

- сообщения 1–3 — ввод данных и первичная проверка (О1);
- фрагмент `break` — ошибка формата или дата в будущем, подсчёт не запускается;
- сообщения 5–8 — получение справочника и проверка границ R1–R5 в модуле подсчёта;
- фрагмент `alt`, первая ветвь — подсчёт (О3–О5), сохранение (О6) и ответ 201 (О7);
- фрагмент `alt`, вторая ветвь — исключение LoadRuleViolation или UnknownExercise, запись в журнал отказов и ответ 422, тренировка не сохраняется.

## Уточнённая архитектура (UML Components)

![UML Components](diagrams/fig_components.png)

Исходник: [diagrams/fig_components.drawio](diagrams/fig_components.drawio).

Что изменилось относительно C4 Container из задания 2:

- контейнер «API-сервис» раскрыт до компонентов с интерфейсами IWorkoutAPI, ILoadCalculator, IStorage;
- выделены «Схемы запросов» — проверка формата отделена от правила подсчёта;
- выделены «Обработчики ошибок» — единый перевод исключений правила в ответ 422;
- «Идентификация» показана заглушкой, которую заменит аутентификация T-02;
- добавлен тестовый контур — модульные тесты вызывают ILoadCalculator напрямую, интеграционные идут через HTTP.

## Diagram-as-code (Mermaid)

Та же диаграмма последовательности в Mermaid. GitHub отображает её прямо на странице.

```mermaid
sequenceDiagram
    autonumber
    actor A as Спортсмен
    participant UI as Веб-интерфейс
    participant API as API (app/main.py)
    participant LC as Подсчёт нагрузки (app/load_calc.py)
    participant DB as Хранилище (app/storage.py)

    A->>UI: заполнить форму, «Сохранить»
    UI->>+API: POST /workouts + X-Athlete-Id
    API->>API: О1: проверка формата и даты
    break формат неверен или дата в будущем
        API-->>UI: 422, detail у поля
    end
    API->>DB: exercises()
    DB-->>API: справочник: вид, k, active
    API->>+LC: calculate_load(items, catalog)
    LC->>LC: О2, О2а: справочник и границы R1–R5
    alt границы R1–R7 соблюдены
        LC->>LC: О3–О5: тоннаж, время, дистанция, R6, индекс, R7
        LC-->>API: тоннаж, время, дистанция, индекс
        API->>DB: save_workout() — О6
        DB-->>API: id тренировки
        API-->>UI: 201 Created, карточка
        UI-->>A: карточка, индекс 45,0
    else нарушено правило R1–R7 или упражнение неактивно
        LC-->>-API: LoadRuleViolation(rule, field, value)
        API->>DB: log_violation()
        DB-->>API: запись в журнале отказов
        API-->>-UI: 422 LOAD_RULE_VIOLATION
        UI-->>A: ошибка у поля, тренировка не сохранена
    end
```

Исходный файл: [diagrams/sequence.mmd](diagrams/sequence.mmd).
