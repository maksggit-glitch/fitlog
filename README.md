# «ТренерОнлайн» (FitLog)

[![CI](https://github.com/maksggit-glitch/fitlog/actions/workflows/ci.yml/badge.svg)](https://github.com/maksggit-glitch/fitlog/actions/workflows/ci.yml)

Учебный проект по дисциплине «Разработка приложений», вариант 12 «Учёт личных тренировок».

- Основной сценарий: регистрация тренировки.
- Ключевой алгоритм: подсчёт суммарной нагрузки.
- Автор: Галкин Максим.

## Состав документации

| Файл | Содержание |
|---|---|
| [docs/01-requirements.md](docs/01-requirements.md) | Проблема, роли, границы, ограничения, ФТ-01…ФТ-08, НФТ-01…НФТ-04 |
| [docs/02-scenarios.md](docs/02-scenarios.md) | Пользовательские сценарии 1–5 и критерии приёмки |
| [docs/03-backlog.md](docs/03-backlog.md) | Product backlog, приоритеты, первая итерация |
| [docs/04-iteration-plan.md](docs/04-iteration-plan.md) | Подход Scrumban, план итерации 1, DoD |
| [docs/05-algorithm.md](docs/05-algorithm.md) | Декомпозиция ключевой функции, псевдокод |
| [docs/06-prototype.md](docs/06-prototype.md) | Макеты трёх экранов и связь со сценариями |
| [docs/07-architecture.md](docs/07-architecture.md) | Компоненты, запреты, диаграмма C4 Container |
| [docs/08-data-model.md](docs/08-data-model.md) | ER-модель и данные сценария |
| [docs/09-api.md](docs/09-api.md) | Контракт API |
| [docs/10-traceability.md](docs/10-traceability.md) | Трассировка: требования → backlog → алгоритм → код → тесты |
| [docs/11-behavior.md](docs/11-behavior.md) | Sequence ключевого сценария, UML Components, Mermaid |
| [docs/12-tests.md](docs/12-tests.md) | 22 тест-кейса, прогоны, дефект DEF-01 |
| [docs/13-refactoring.md](docs/13-refactoring.md) | Рефакторинг подсчёта нагрузки: до и после |
| [docs/14-tech-debt.md](docs/14-tech-debt.md) | Технический долг с приоритетами |
| [docs/15-ci-cd.md](docs/15-ci-cd.md) | План CI/CD и конвейер GitHub Actions |
| [docs/16-security-retro.md](docs/16-security-retro.md) | Чек-лист безопасной разработки и ретроспектива |
| [docs/release-notes-v0.3.0.md](docs/release-notes-v0.3.0.md) | Release notes v0.3.0, инструкция демонстрации, состав поставки |
| [CHANGELOG.md](CHANGELOG.md) | Журнал изменений по версиям |
| [docs/changes/CR-01.md](docs/changes/CR-01.md) | Изменение правила подсчёта нагрузки |

## Запуск прототипа

Нужен Python 3.11 или новее.

```powershell
git clone https://github.com/maksggit-glitch/fitlog.git
cd fitlog
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Тесты и проверки: `pip install -r requirements-dev.txt`, затем `python -m pytest` и `ruff check app tests`.

После запуска открыть `http://127.0.0.1:8000/docs` (Swagger UI). База `fitlog.db` создаётся автоматически со справочником упражнений и пользователем id = 1.

## Правило подсчёта суммарной нагрузки (кратко)

- Тоннаж = подходы × повторения × вес.
- Индекс = тоннаж / 100 + Σ (минуты кардио × коэффициент): бег 1,0; велосипед 0,8; плавание 1,2.
- Границы R1–R7 и ошибка `LOAD_RULE_VIOLATION` описаны в [docs/01-requirements.md](docs/01-requirements.md).
- Эталон: жим 3×10×50 кг + бег 30 мин 5 км → тоннаж 1500 кг, индекс 45,0.
