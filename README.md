# Gym Tracker

Дневник тренировок. Консольное приложение: строку из зала (`Жим 80x4x4`) программа разбирает, считает тоннаж и оценочный 1ПМ и сохраняет подходы в PostgreSQL.

Срок сдачи — 21 декабря 2026. Ниже план, по которому проект до этого дня достраивается.

## Как запустить

Нужен Python 3.10 или новее, PostgreSQL и `psycopg2`.

```bash
createdb gym_tracker
psql -d gym_tracker -f docs/schema_draft.sql
cd ~/Desktop/gym_tracker
python3 cli.py
```

Подключение задаётся переменными окружения `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD` (по умолчанию `localhost:5432`, база `gym_tracker`, пользователь `postgres`). Для работы нужен хотя бы один пользователь в таблице `users` (`athlete_id=1` по умолчанию) и справочник `muscle_groups`.

Примеры ввода:

```text
Жим 80x4x4
Жим 80 на 6,5,4
Брусья +20x8x3
```

Команды: `metrics` — последние записи из базы с тоннажем и 1ПМ, `выход` — закрыть. После каждого введённого подхода показываются последние метрики.

## Что делает код

```text
cli.py              ввод, печать метрик
core/parser.py      строка -> упражнение, вес, повторения
core/calculator.py  тоннаж, 1ПМ по Эпли, подсказка по прогрессии
db/connection.py    подключение к PostgreSQL (DatabaseConnection, контекстный менеджер)
db/repository.py    сохранение тренировки, чтение метрик (v_set_metrics)
desktop/            заготовка под PyQt5-клиент (пока пусто)
docs/schema_draft.sql  DDL схемы и view v_set_metrics
```

Парсер понимает два вида записи. `80x4x4` — четыре подхода по четыре повторения. `80 на 6,5,4` — три подхода с разным числом повторений. Плюс перед весом (`+20`) означает добавленный вес, например на брусьях. Короткие имена (`жим`, `bench`, `rdl`) приводятся к одному названию.

Формула Эпли: `вес * (1 + повторения / 30)`. Подсказка пока смотрит только на текущий ввод: если худший подход отстал от первого на 2 повторения или больше, вес не повышается; иначе следующий шаг +2.5 кг. Сравнение с прошлыми тренировками появится, когда записи начнут сохраняться.

## Почему сейчас без базы

Прототипу нужно показать разбор строки и расчёт. Для этого хватает списка в памяти, и показ не зависит от того, запущен ли PostgreSQL. Слой расчёта уже отделён от ввода: `calculator.py` не знает, откуда взялись числа. На этапе 2 тот же разбор будет писать строки в `workout_sets`, а не в список.

Черновик слоя доступа к PostgreSQL лежит в `db/` (`connection.py`, `repository.py`). Сегодня `cli.py` его не импортирует и без запущенной базы не падает.

## Будущая база

Схема в третьей нормальной форме: группа мышц, упражнение и роль человека хранятся в одном месте и дальше только ссылаются по id. Выполненный подход (`workout_sets`) не смешан с заданием тренера (`training_targets`).

Роли: `athlete` ведёт свои тренировки, `coach` назначает цикл и цели своим подопечным, `admin` отвечает за справочники зала. Связь тренера и подопечного — таблица `coach_athletes`.

```mermaid
erDiagram
    USERS ||--o{ COACH_ATHLETES : "coach_id"
    USERS ||--o{ COACH_ATHLETES : "athlete_id"
    USERS ||--o{ TRAINING_CYCLES : "athlete_id"
    USERS ||--o{ TRAINING_CYCLES : "coach_id"
    USERS ||--o{ WORKOUTS : "athlete_id"
    USERS ||--o{ AUDIT_LOG : "actor_id"

    MUSCLE_GROUPS ||--o{ EXERCISES : "muscle_group_id"
    EXERCISES ||--o{ TRAINING_TARGETS : "exercise_id"
    EXERCISES ||--o{ WORKOUT_SETS : "exercise_id"

    TRAINING_CYCLES ||--o{ TRAINING_TARGETS : "cycle_id"
    TRAINING_CYCLES ||--o{ WORKOUTS : "cycle_id"
    WORKOUTS ||--o{ WORKOUT_SETS : "workout_id"

    USERS {
        int id PK
        text username
        text full_name
        text role "athlete | coach | admin"
    }
    COACH_ATHLETES {
        int coach_id PK
        int athlete_id PK
        date assigned_at
    }
    MUSCLE_GROUPS {
        int id PK
        text name
    }
    EXERCISES {
        int id PK
        text name
        int muscle_group_id FK
        text exercise_type
    }
    TRAINING_CYCLES {
        int id PK
        int athlete_id FK
        int coach_id FK
        text title
        date starts_on
        date ends_on
    }
    TRAINING_TARGETS {
        int id PK
        int cycle_id FK
        int exercise_id FK
        numeric target_weight
        int target_reps
        int target_sets
        text recommendation
    }
    WORKOUTS {
        int id PK
        int athlete_id FK
        int cycle_id FK
        date workout_date
        text notes
    }
    WORKOUT_SETS {
        int id PK
        int workout_id FK
        int exercise_id FK
        int set_number
        numeric weight_kg
        int reps
        numeric rpe
    }
    AUDIT_LOG {
        int id PK
        int actor_id FK
        text table_name
        int record_id
        text action
        jsonb old_data
        jsonb new_data
    }
```

Черновик DDL: [`docs/schema_draft.sql`](docs/schema_draft.sql). Это документ, не подключённый скрипт.

## План до 21 декабря

Старт — вторник 24 ноября, защита — понедельник 21 декабря.

### Этап 1. Архитектура, парсер и консоль — готово (24–30 ноября)

- Слои разделены: разбор строки, расчёт и ввод не смешаны.
- Парсер принимает запись из зала и проверяет числа.
- Консоль показывает историю сессии, тоннаж, 1ПМ и подсказку.
- Схема будущей базы описана диаграммой и SQL-черновиком.

### Этап 2. PostgreSQL и миграции (1–7 декабря)

- Поднять базу по `docs/schema_draft.sql` и завести справочники групп мышц и упражнений.
- Перенести сохранение из списка в памяти в таблицы `workouts` и `workout_sets`.
- Оставить парсер и калькулятор как есть: меняется только место, куда кладётся результат.
- Проверить, что без запущенной базы консоль по-прежнему честно сообщает об ошибке, а не падает молча.

### Этап 3. Роли и циклы (8–14 декабря)

- Развести вход по ролям `athlete`, `coach`, `admin`.
- Связка `coach_athletes`: тренер видит только своих подопечных.
- Тренер создаёт `training_cycles`, ставит целевой вес и повторения, пишет рекомендацию в `training_targets`.
- Админ ведёт справочник упражнений, атлет вводит факт тренировки.

### Этап 4. Прогрессия и аналитика (15–18 декабря)

- Подсказка смотрит не на одну строку, а на прошлые подходы этого упражнения.
- Сравнение с целевым весом тренера: план рядом с фактом.
- Короткая сводка по циклу: тоннаж по дням и по группам мышц.

### Этап 5. Проверка и защита (19–21 декабря)

- Прогнать парсер на кривых строках и калькулятор на известных числах.
- Пройти сценарий целиком: тренер поставил цель, атлет ввёл тренировку, в журнале видно, кто менял запись.
- Убрать черновые допущения и подготовить показ 21 декабря.
