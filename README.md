# Gym Tracker

Дневник тренировок с умной прогрессией нагрузок. REST API на FastAPI + PostgreSQL.

**Дедлайн:** 21 декабря 2026  
**Статус:** Этапы 2–4 и JWT-аутентификация проверены на отдельной тестовой PostgreSQL-базе `gym_tracker_test`: логин и защита маршрутов токеном, права тренера и изоляция чужих данных (403), завершение CLI-тренировки, `prev_weight_kg` предыдущей тренировки и план-факт по привязанному к циклу завершённому занятию.

---

## 📅 План практики по дням

> **Как читать:** первый день содержит общий план всех этапов. Последующие дни — ссылки на коммиты GitHub, что делалось в этот день.

### 📌 Общий план (24 ноября – 21 декабря)

| Период | Этап | Цель | Статус |
|--------|------|------|--------|
| **24–30 ноя** | **Этап 1** | Архитектура, парсер, консоль | ✅ Завершён |
| **1–7 дек** | **Этап 2** | PostgreSQL и база данных | ✅ Завершён |
| **3 дек** | **Этап 3** | Роли, сессии, прогрессия, API | ✅ Завершён |
| **4–10 дек** | **Этап 4** | Циклы, цели, аналитика | ✅ Завершён; циклы, цели и план-факт проверены на тестовой БД |
| **11–18 дек** | **Этап 5** | Аутентификация, тесты, продакшен | ⏳ Ожидает |
| **19–21 дек** | **Этап 6** | Финальная полировка и защита | ⏳ Ожидает |

---

### 🗓 День 1 — 24 ноября (вторник) — Старт, план на все дни

**План этапов** (см. таблицу выше). В этот день заложена архитектура: разделение на слои `core/`, `db/`, `api.py`, CLI прототип.

🔗 **Коммиты:**  
- [`87d43f6`](https://github.com/asubajzangir-web/gym-tracker/commit/87d43f6) — Initial checkpoint: CLI prototype, roadmap and schema draft

---

### 🗓 День 2 — 25 ноября (среда)

🔗 **Коммиты:** *(нет коммитов в этот день — выходной/подготовка)*

---

### 🗓 День 3 — 26 ноября (четверг)

🔗 **Коммиты:** *(нет коммитов в этот день)*

---

### 🗓 День 4 — 27 ноября (пятница) — Чекпоинт: CLI, парсер, калькулятор, DB layer

🔗 **Коммиты:**
- [`a89b290`](https://github.com/asubajzangir-web/gym-tracker/commit/a89b290) — Clean code
- [`6515a06`](https://github.com/asubajzangir-web/gym-tracker/commit/6515a06) — Checkpoint demo: CLI, parser, calculator and DB layer
- [`329e708`](https://github.com/asubajzangir-web/gym-tracker/commit/329e708) — Clean SQL schema

**Что сделано:** работающий CLI, парсер строк `"Жим 80x4x4"`, калькулятор тоннажа/1RM, слой БД.

---

### 🗓 День 5 — 28 ноября (суббота) — Выходной

---

### 🗓 День 6 — 29 ноября (воскресенье) — Выходной

---

### 🗓 День 7 — 30 ноября (понедельник) — Выходной

---

### 🗓 День 8 — 1 декабря (вторник) — Sync DB contract, CLI cleanup, README

🔗 **Коммиты:**
- [`6335c25`](https://github.com/asubajzangir-web/gym-tracker/commit/6335c25) — Sync DB contract, clean up CLI and update README

**Что сделано:** синхронизация контракта БД, чистка CLI, обновлён README.

---

### 🗓 День 9 — 2 декабря (среда)

🔗 **Коммиты:** *(нет коммитов в этот день)*

---

### 🗓 День 10 — 3 декабря (четверг) — **МАЖОРНЫЙ РЕЛИЗ: Этап 2-3** — Доменная модель, REST API, прогрессия

🔗 **Коммиты:**
- [`68aac4c` / `726505a`](https://github.com/asubajzangir-web/gym-tracker/commit/68aac4c) — Add documentation: endpoints overview and quickstart guide
- [`ab7efbb`](https://github.com/asubajzangir-web/gym-tracker/commit/ab7efbb) — Update contributors
- [`e4f514b`](https://github.com/asubajzangir-web/gym-tracker/commit/e4f514b) — Fix syntax errors
- [`75dc61d`](https://github.com/asubajzangir-web/gym-tracker/commit/75dc61d) — Fix CLI: save_parsed_workout compatibility wrapper
- [`74909d9`](https://github.com/asubajzangir-web/gym-tracker/commit/74909d9) — Fix session lookup and API smoke test
- **Основной коммит:** [`9a81fbe` / `68aac4c`](https://github.com/asubajzangir-web/gym-tracker/commit/9a81fbe) — Major refactor: domain model, REST API, progression engine

**Что сделано (Этап 2-3):**
- ✅ **Доменная модель:** `TrainingSession` (статусы: in_progress/completed/cancelled), `WorkoutSet`, роли athlete/trainer/admin
- ✅ **Изоляция данных:** все запросы фильтруются по `athlete_id` через `core/permissions.py`
- ✅ **Умная прогрессия:** `ProgressionEngine` — рекомендации increase_weight / keep_weight / deload / first_time
- ✅ **REST API (FastAPI):** 21 эндпойнт, Pydantic-валидация, проверка прав, Swagger UI
- ✅ **БД:** миграция `coach` → `trainer`, индексы, seed-данные (6 пользователей, 25+ упражнений, цикл)
- ✅ **Документация:** `docs/API_DOCS.md`, `docs/ENDPOINTS_OVERVIEW.md`, `docs/QUICKSTART.md`, `scripts/test_api.sh`

---

### 🗓 День 11 — 4 декабря (пятница) — Fix: права тренера, листинг сессий

🔗 **Коммиты:**
- [`0d16aa8`](https://github.com/asubajzangir-web/gym-tracker/commit/0d16aa8) — Fix trainer permissions and session listing

**Что сделано:** исправлены права доступа тренера к списку сессий атлетов.

---

### 🗓 День 12 — 5 декабря (суббота) — Выходной

---

### 🗓 День 13 — 6 декабря (воскресенье) — Выходной

---

### 🗓 День 14 — 7 декабря (понедельник) — Выходной

---

### 🗓 День 15 — 8 декабря (вторник) — **Этап 4: Циклы, цели, аналитика**

**План на этап 4 (4–10 дек):**
- [x] Проверить эндпойнты `training_cycles` и `training_targets` на отдельной PostgreSQL-базе
- [x] Проверить сравнение плана и факта `GET /cycles/{cycle_id}/plan-vs-fact` на отдельной PostgreSQL-базе
- [ ] Графики прогресса: тоннаж по дням, динамика 1RM
- [ ] Экспорт/визуализация метрик

---

### 🗓 День 16 — 9 декабря (среда)

*План: продолжить Этап 4*

---

### 🗓 День 17 — 10 декабря (четверг)

*План: завершить Этап 4*

---

### 🗓 День 18 — 11 декабря (пятница) — **Этап 5: Аутентификация, тесты, продакшен**

**План на этап 5 (11–18 дек):**
- [x] JWT-аутентификация (парольный вход и проверка ролей по токену; проверено на тестовой БД)
- [ ] Юнит-тесты для `ProgressionEngine` и API
- [ ] Docker-контейнеризация
- [ ] Deploy-скрипты

---

### 🗓 День 19 — 12 декабря (суббота) — Выходной

---

### 🗓 День 20 — 13 декабря (воскресенье) — Выходной

---

### 🗓 День 21 — 14 декабря (понедельник) — Выходной

---

### 🗓 День 22 — 15 декабря (вторник)

*План: продолжить Этап 5*

---

### 🗓 День 23 — 16 декабря (среда)

*План: продолжить Этап 5*

---

### 🗓 День 24 — 17 декабря (четверг)

*План: продолжить Этап 5*

---

### 🗓 День 25 — 18 декабря (пятница)

*План: завершить Этап 5*

---

### 🗓 День 26 — 19 декабря (суббота) — **Этап 6: Финальная полировка и защита**

**План на этап 6 (19–21 дек):**
- [ ] Обновить CLI под новую доменную модель
- [ ] Создать demo-сценарий для показа
- [ ] Подготовить презентацию

---

### 🗓 День 27 — 20 декабря (воскресенье) — Выходной

---

### 🗓 День 28 — 21 декабря (понедельник) — **ДЕДЛАЙН / ЗАЩИТА**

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

# Вариант А — чистая установка по полной схеме из docs/
psql -U postgres -d gym_tracker -f docs/schema.sql
psql -U postgres -d gym_tracker -f docs/seed_data.sql
```

> ⚠️ `docs/schema.sql` содержит `DROP TABLE ... CASCADE` и удаляет все данные. Не запускайте его на существующей базе с данными.

Если база уже создана старой схемой (таблицы `coach_athletes` и т.д.), применяйте миграции по порядку:

```bash
# Миграция 001: coach → trainer
psql -U postgres -d gym_tracker -f docs/migration_001_trainer_rename.sql

# Миграция 002: prev_weight_kg = вес последнего подхода предыдущей завершённой тренировки
# (безопасно: пересоздаёт только view v_set_metrics, данные не трогает)
psql -U postgres -d gym_tracker -f docs/migration_002_fix_prev_weight.sql

# Миграция 003: добавить хэш пароля для входа
psql -U postgres -d gym_tracker -f docs/migration_003_add_password_auth.sql

# Засеять справочники и тестовых пользователей (если ещё не засевали)
psql -U postgres -d gym_tracker -f docs/seed_data.sql
```

**Переменные окружения** (настрой DB-подключения):
```bash
export DB_HOST=localhost
export DB_PORT=5432
export DB_NAME=gym_tracker
export DB_USER=postgres
export DB_PASSWORD='your-local-postgres-password'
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

**Тренировочные циклы и цели:**
- `POST /cycles` — создать цикл (trainer — своему атлету, admin — любому)
- `GET /cycles` — список циклов (trainer — свои; athlete/admin — с `?athlete_id=`)
- `GET /cycles/{cycle_id}` — детали цикла
- `POST /cycles/{cycle_id}/targets` — добавить целевую цель (нельзя атлету; тренер — только свой цикл)
- `GET /cycles/{cycle_id}/targets` — список целей цикла
- `GET /cycles/{cycle_id}/plan-vs-fact` — факт по циклу против плана тренера

**Прогрессия и метрики:**
- `POST /progression/{exercise_name}` — рекомендация по прогрессии
- `GET /metrics` — последние метрики атлета

Полная документация: [`docs/API_DOCS.md`](docs/API_DOCS.md)

### ✅ Проверка прав (Permissions)

Модуль `core/permissions.py` обеспечивает:
- Изоляцию данных атлетов
- Проверку связей trainer ↔ athlete
- Роль-based access control
- `require_manage_athlete` — атлет/тренер работают только со «своим» атлетом
- `require_manage_cycle` — тренер работает только со своим циклом (`trainer_id`), атлет — только со своим

API использует логин и пароль: пароль хранится в БД только как PBKDF2-хэш, а защищённые запросы требуют подписанный JWT. Для подписи задай `JWT_SECRET` случайным значением длиной не менее 32 символов. Для существующих пользователей сначала примени миграцию 003 и установи пароль командой `python3 set_password.py`. Не публикуй API без HTTPS и безопасного хранения секрета.

---

## Структура проекта

```
gym_tracker/
├── api.py                      FastAPI приложение (эндпойнты, JWT-middleware)
├── cli.py                      Консольный интерфейс
├── set_password.py             Установка пароля пользователя (хеш в БД)

├── requirements.txt            Зависимости Python
│
├── core/
│   ├── aliases.py              Словарь алиасов упражнений (69 вариантов)
│   ├── auth.py                 Хеш паролей и подписанный JWT-токен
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
│   ├── schema.sql              Полная схема БД (с DROP TABLE — только для чистой установки)
│   ├── schema_draft.sql        Черновик схемы (устарел)
│   ├── migration_001_trainer_rename.sql  Миграция coach→trainer
│   ├── migration_002_fix_prev_weight.sql Миграция prev_weight_kg (только view, безопасна)
│   ├── migration_003_add_password_auth.sql Миграция password_hash для входа
│   └── seed_data.sql           Справочники и тестовые данные
│
├── docs/API_DOCS.md                 Документация API и примеры curl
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
# 0. Войти и сохранить токен (пароль пользователю из seed задаётся через set_password.py)
TOKEN=$(curl -s -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"athlete_alex","password":"YOUR_PASSWORD"}' | jq -r .access_token)

# 1. Создать сессию
curl -X POST http://localhost:8000/sessions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"athlete_id": 4, "notes": "Грудь и трицепс"}'
# → session_id = 8

# 2. Добавить подходы: Жим лёжа
curl -X POST http://localhost:8000/sessions/8/sets \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"exercise_name": "Жим лёжа", "weight_kg": 80.0, "reps": 8}'

curl -X POST http://localhost:8000/sessions/8/sets \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"exercise_name": "Жим лёжа", "weight_kg": 80.0, "reps": 8}'

curl -X POST http://localhost:8000/sessions/8/sets \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"exercise_name": "Жим лёжа", "weight_kg": 80.0, "reps": 7}'

# 3. Получить рекомендацию по прогрессии
curl -X POST http://localhost:8000/progression/Жим%20лёжа \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"reps_list": [8, 8, 7], "weight_kg": 80.0, "target_reps_min": 6, "target_reps_max": 10}'

# → Вердикт: "keep_weight" (выровняй подходы) или "increase_weight" (повышай до 82.5 кг)

# 4. Завершить сессию
curl -X POST http://localhost:8000/sessions/8/complete \
  -H "Authorization: Bearer $TOKEN"

# 5. Посмотреть метрики
curl http://localhost:8000/metrics?athlete_id=4\&limit=5 \
  -H "Authorization: Bearer $TOKEN"
```

CLI напрямую обращается к БД без JWT: ID атлета задаётся переменной `GYM_TRACKER_ATHLETE_ID` (это настройка тестового запуска, а не аутентификация пользователя).

Больше примеров в [`docs/API_DOCS.md`](docs/API_DOCS.md)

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
   - 21 эндпойнт для всех операций (Этап 4 добавил циклы, цели и план-факт: `/cycles`, `/cycles/{id}`, `/cycles/{id}/targets`, `/cycles/{id}/plan-vs-fact`)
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
