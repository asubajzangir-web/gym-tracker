# Gym Tracker

Дневник тренировок с умной прогрессией нагрузок. REST API на FastAPI + PostgreSQL.

**Дедлайн:** 21 декабря 2026  
**Статус:** Этап 2-3 завершён (3 декабря 2026) — доменная модель, API, прогрессия

---

## Быстрый старт

### 1. Установка зависимостей

```bash
pip install -r requirements.txt
```

### 2. Настройка базы данных

```bash
# Создать базу
createdb -U postgres gym_tracker

# Применить миграцию (coach → trainer, добавить статус сессий, индексы)
psql -U postgres -d gym_tracker -f docs/migration_001_trainer_rename.sql

# Засеять справочники и тестовых пользователей
psql -U postgres -d gym_tracker -f docs/seed_data.sql
```

**Переменные окружения** (опционально):
```bash
export DB_HOST=localhost
export DB_PORT=5432
export DB_NAME=gym_tracker
export DB_USER=postgres
export DB_PASSWORD=postgres
```

### 3. Запуск API

```bash
python3 api.py
# или
uvicorn api:app --reload --host 0.0.0.0 --port 8000
```

API: `http://localhost:8000`  
Документация (Swagger): `http://localhost:8000/docs`

---

## Что реализовано

### ✅ Доменная модель

**Роли:**
- **athlete** — атлет, ведёт свои тренировки
- **trainer** — тренер, управляет атлетами и тренировочными циклами
- **admin** — администратор, управляет пользователями

**Сущности:**
- **Training Session** — полноценная тренировочная сессия (группировка подходов)
- **Workout Set** — подход в рамках сессии (вес, повторения, RPE)
- **Progression Engine** — умный движок прогрессии нагрузок

### ✅ Изоляция данных

Все запросы фильтруются по `athlete_id`:
- Атлет видит только свои данные
- Тренер видит только своих атлетов
- Админ видит всё

### ✅ Умная прогрессия нагрузок

Движок `core/progression.py` анализирует историю и выдаёт рекомендации:
- **increase_weight** — стабильные подходы, повышай вес
- **keep_weight** — есть просадка, добирай повторы
- **deload** — застой 3+ тренировок, нужна разгрузка
- **first_time** — первая тренировка по упражнению

Учитывает:
- Целевой диапазон повторений (например, 3-5 для силы, 8-12 для гипертрофии)
- Разброс повторений между подходами (стабильность)
- Историю выполнения упражнения конкретным атлетом

### ✅ REST API (FastAPI)

**Пользователи:**
- `POST /users/register` — регистрация (с проверкой прав)
- `GET /users/me` — информация о текущем пользователе
- `GET /users` — список (admin)

**Связи тренер ↔ атлет:**
- `POST /trainers/{trainer_id}/athletes/{athlete_id}` — привязка
- `GET /trainers/{trainer_id}/athletes` — список атлетов тренера

**Тренировочные сессии:**
- `POST /sessions` — создать сессию
- `GET /sessions` — список сессий атлета (с фильтрами)
- `GET /sessions/{session_id}` — детали сессии
- `POST /sessions/{session_id}/complete` — завершить сессию

**Подходы:**
- `POST /sessions/{session_id}/sets` — добавить подход
- `GET /sessions/{session_id}/sets` — все подходы сессии

**Прогрессия и метрики:**
- `POST /progression/{exercise_name}` — рекомендация по прогрессии
- `GET /metrics` — последние метрики атлета

Полная документация: [`API_DOCS.md`](API_DOCS.md)

### ✅ Проверка прав (Permissions)

Модуль `core/permissions.py` обеспечивает:
- Изоляцию данных атлетов
- Проверку связей trainer ↔ athlete
- Роль-based access control

---

## Структура проекта

```
gym_tracker/
├── api.py                      FastAPI приложение (эндпойнты)
├── cli.py                      Консольный интерфейс (legacy, будет обновлён)
├── requirements.txt            Зависимости Python
│
├── core/
│   ├── aliases.py              Словарь алиасов упражнений (69 вариантов)
│   ├── calculator.py           Расчёт тоннажа, 1RM по Эпли
│   ├── parser.py               Парсер строк типа "Жим 80x4x4"
│   ├── permissions.py          Проверка прав доступа по ролям
│   └── progression.py          Движок умной прогрессии нагрузок
│
├── db/
│   ├── connection.py           Контекстный менеджер для PostgreSQL
│   └── repository.py           Слой доступа к данным (CRUD)
│
├── docs/
│   ├── schema.sql              Идемпотентная схема БД (полная)
│   ├── schema_draft.sql        Черновик схемы (устарел)
│   ├── migration_001_trainer_rename.sql  Миграция coach→trainer
│   └── seed_data.sql           Справочники и тестовые данные
│
├── API_DOCS.md                 Документация API и примеры curl
└── README.md                   Этот файл
```

---

## Схема базы данных

**Основные таблицы:**
- `users` — пользователи (athlete, trainer, admin)
- `trainer_athletes` — связи тренер ↔ атлет
- `muscle_groups` — группы мышц (Грудь, Спина, Ноги, Плечи, Руки, Общее)
- `exercises` — упражнения (25+ предзаполненных)
- `training_cycles` — тренировочные циклы (программы от тренера)
- `training_targets` — целевые показатели по упражнениям в рамках цикла
- `workouts` — тренировочные сессии (статус: in_progress, completed, cancelled)
- `workout_sets` — подходы в рамках сессии
- `audit_log` — журнал действий

**View:**
- `v_set_metrics` — метрики по подходам (тоннаж, 1RM, прошлый вес)

Схема в третьей нормальной форме, все FK и CHECK constraints на месте.

---

## Примеры использования

### Сквозной сценарий через API

```bash
# 1. Создать сессию
curl -X POST http://localhost:8000/sessions \
  -H "Content-Type: application/json" \
  -d '{"athlete_id": 4, "notes": "Грудь и трицепс"}'
# → session_id = 8

# 2. Добавить подходы: Жим лёжа
curl -X POST http://localhost:8000/sessions/8/sets \
  -H "Content-Type: application/json" \
  -d '{"exercise_name": "Жим лёжа", "weight_kg": 80.0, "reps": 8}'

curl -X POST http://localhost:8000/sessions/8/sets \
  -H "Content-Type: application/json" \
  -d '{"exercise_name": "Жим лёжа", "weight_kg": 80.0, "reps": 8}'

curl -X POST http://localhost:8000/sessions/8/sets \
  -H "Content-Type: application/json" \
  -d '{"exercise_name": "Жим лёжа", "weight_kg": 80.0, "reps": 7}'

# 3. Получить рекомендацию по прогрессии
curl -X POST http://localhost:8000/progression/Жим%20лёжа \
  -H "Content-Type: application/json" \
  -d '{"reps_list": [8, 8, 7], "weight_kg": 80.0, "target_reps_min": 6, "target_reps_max": 10}'

# → Вердикт: "keep_weight" (выровняй подходы) или "increase_weight" (повышай до 82.5 кг)

# 4. Завершить сессию
curl -X POST http://localhost:8000/sessions/8/complete

# 5. Посмотреть метрики
curl http://localhost:8000/metrics?athlete_id=4&limit=5
```

Больше примеров в [`API_DOCS.md`](API_DOCS.md)

---

## Тестовые пользователи (seed data)

```
admin          | Системный Администратор   | admin
trainer_ivan   | Иван Петров               | trainer
trainer_maria  | Мария Сидорова            | trainer
athlete_alex   | Алексей Иванов            | athlete
athlete_dmitry | Дмитрий Смирнов           | athlete
athlete_anna   | Анна Козлова              | athlete
```

**Связи:**
- `trainer_ivan` → `athlete_alex`, `athlete_dmitry`
- `trainer_maria` → `athlete_anna`

**Тренировочный цикл:**
- Атлет `athlete_alex` имеет цикл "Силовой цикл — зима 2026" с целевыми показателями:
  - Жим лёжа: 100 кг × 5 × 5
  - Приседания: 120 кг × 5 × 5
  - Становая тяга: 140 кг × 3 × 3

---

## План до 21 декабря

### ✅ Этап 1 (24–30 ноября): Архитектура, парсер, консоль
- Слои разделены, парсер готов, CLI показывает метрики

### ✅ Этап 2 (1–7 декабря): PostgreSQL и база
- База поднята, схема в 3НФ, view для метрик

### ✅ Этап 3 (3 декабря): Роли, сессии, прогрессия, API
- **Регистрация и роли** (athlete, trainer, admin)
- **Привязка атлетов к тренерам**
- **Тренировочные сессии как полноценная сущность**
- **Изоляция данных по athlete_id** (фильтрация всех запросов)
- **Умная прогрессия нагрузок** (`ProgressionEngine`)
- **REST API** (FastAPI, 15 эндпойнтов, проверка прав)

### ⏳ Этап 4 (4–10 декабря): Циклы, цели, аналитика
- Эндпойнты для `training_cycles` и `training_targets`
- Сравнение факта с планом тренера
- Графики прогресса (тоннаж по дням, динамика 1RM)

### ⏳ Этап 5 (11–18 декабря): Аутентификация, тесты, продакшен
- JWT-аутентификация (сейчас заглушка `get_current_user_id()`)
- Юнит-тесты для `ProgressionEngine`, API
- Docker-контейнеризация
- Deploy-скрипты

### ⏳ Этап 6 (19–21 декабря): Финальная полировка и защита
- Обновить CLI под новую доменную модель
- Создать demo-сценарий для показа
- Подготовить презентацию

---

## Технологии

- **Backend:** Python 3.10+, FastAPI, Uvicorn
- **Database:** PostgreSQL 14+, psycopg2
- **Domain logic:** Dataclasses, type hints
- **Validation:** Pydantic
- **Documentation:** OpenAPI (Swagger UI)

---

## Ключевые улучшения в этом релизе (3 декабря)

1. **Доменная модель переработана:**
   - Добавлена сущность `TrainingSession` (группировка подходов одной тренировки)
   - Статус сессии: `in_progress`, `completed`, `cancelled`
   - `workout_date` изменён на `timestamptz` для точности

2. **Изоляция данных:**
   - Все запросы фильтруются по `athlete_id`
   - Проверка прав через модуль `permissions.py`
   - Тренер видит только своих атлетов, атлет — только свои данные

3. **Умная прогрессия нагрузок:**
   - `ProgressionEngine` анализирует историю упражнения
   - Учитывает целевой диапазон повторений, стабильность подходов, застой
   - Выдаёт понятные рекомендации: повышать вес / добирать повторы / разгружаться

4. **REST API:**
   - 15 эндпойнтов для всех операций
   - Проверка прав на каждом эндпойнте
   - Pydantic-валидация входных данных
   - Swagger UI из коробки

5. **База данных:**
   - Миграция `coach` → `trainer` (консистентность терминологии)
   - Добавлены индексы для производительности
   - Seed-данные с примерами (6 пользователей, 25+ упражнений, тренировочный цикл)

---

## Контакты

**Проект:** https://github.com/asubajzangir-web/gym-tracker  
**Автор:** Zhangir Asubay

---

## Лицензия

MIT
