# Gym Tracker API — Документация и примеры

Дневник тренировок с умной прогрессией нагрузок. REST API на FastAPI + PostgreSQL.

## Запуск API

```bash
# Установить зависимости
pip install -r requirements.txt

# Запустить сервер
python3 api.py
# или
uvicorn api:app --reload --host 0.0.0.0 --port 8000
```

API будет доступен на `http://localhost:8000`

Интерактивная документация (Swagger UI): `http://localhost:8000/docs`

---

## Архитектура и доменная модель

### Роли пользователей

- **athlete** — атлет, ведёт свои тренировки
- **trainer** — тренер, управляет своими атлетами и их тренировочными циклами
- **admin** — администратор, управляет пользователями и справочниками

### Ключевые сущности

**Training Session (тренировочная сессия):**
- Группирует все подходы одной тренировки
- Имеет статус: `in_progress`, `completed`, `cancelled`
- Привязана к конкретному атлету
- Опционально связана с тренировочным циклом (программой от тренера)

**Workout Set (подход):**
- Один подход одного упражнения в рамках сессии
- Вес, повторения, RPE (опционально)
- Автоматический расчёт тоннажа и 1RM

**Progression Engine (движок прогрессии):**
- Анализирует историю выполнения упражнения
- Выдаёт рекомендацию: повышать вес, добирать повторы или разгружаться
- Учитывает целевой диапазон повторений и стабильность подходов

### Изоляция данных

Все запросы фильтруются по `athlete_id`:
- Атлет видит только свои данные
- Тренер видит только своих атлетов
- Админ видит всё

---

## Примеры запросов

Кроме `/health` и `/auth/login`, запросы требуют JWT. Сначала задай пароль пользователю через `python3 set_password.py`, выполни вход ниже, затем передавай `access_token` как `Authorization: Bearer <token>`. В Swagger нажми **Authorize** и вставь токен.

### Вход

```bash
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"YOUR_USERNAME","password":"YOUR_PASSWORD"}'
```

Ответ содержит `access_token` и время его жизни в `expires_in`.

### 1. Регистрация и пользователи

#### Информация о текущем пользователе

```bash
curl http://localhost:8000/users/me \
  -H "Authorization: Bearer YOUR_TOKEN"
```

**Ответ:**
```json
{
  "id": 4,
  "username": "athlete_alex",
  "full_name": "Алексей Иванов",
  "role": "athlete"
}
```

#### Регистрация нового атлета (от имени тренера)

```bash
curl -X POST http://localhost:8000/users/register \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "username": "athlete_new",
    "full_name": "Новый Атлет",
    "role": "athlete",
    "password": "YOUR_PASSWORD"
  }'
```

#### Список всех пользователей (admin)

```bash
curl http://localhost:8000/users \
  -H "Authorization: Bearer YOUR_TOKEN"
```

#### Список только атлетов

```bash
curl "http://localhost:8000/users?role=athlete" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

---

### 2. Привязка атлета к тренеру

#### Назначить атлета тренеру

```bash
curl -X POST http://localhost:8000/trainers/2/athletes/4 \
  -H "Authorization: Bearer YOUR_TOKEN"
```

**Ответ:**
```json
{
  "message": "Атлет 4 назначен тренеру 2"
}
```

#### Список атлетов конкретного тренера

```bash
curl http://localhost:8000/trainers/2/athletes \
  -H "Authorization: Bearer YOUR_TOKEN"
```

**Ответ:**
```json
[
  {
    "id": 4,
    "username": "athlete_alex",
    "full_name": "Алексей Иванов",
    "role": "athlete"
  },
  {
    "id": 5,
    "username": "athlete_dmitry",
    "full_name": "Дмитрий Смирнов",
    "role": "athlete"
  }
]
```

---

### 3. Тренировочные сессии

#### Создать новую тренировочную сессию

```bash
curl -X POST http://localhost:8000/sessions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "athlete_id": 4,
    "notes": "Тренировка груди и трицепса",
    "cycle_id": 1
  }'
```

**Ответ:**
```json
{
  "id": 8,
  "athlete_id": 4,
  "workout_date": "2026-12-03T13:17:00.123456+05:00",
  "status": "in_progress",
  "notes": "Тренировка груди и трицепса",
  "cycle_id": 1
}
```

`cycle_id` необязателен. Если он передан, цикл должен существовать и принадлежать тому же атлету.

#### Список сессий конкретного атлета

```bash
# Все сессии (последние 20)
curl "http://localhost:8000/sessions?athlete_id=4" \
  -H "Authorization: Bearer YOUR_TOKEN"

# Только активные (in_progress)
curl "http://localhost:8000/sessions?athlete_id=4&status=in_progress" \
  -H "Authorization: Bearer YOUR_TOKEN"

# Только завершённые, лимит 10
curl "http://localhost:8000/sessions?athlete_id=4&status=completed&limit=10" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

#### Детали конкретной сессии

```bash
curl http://localhost:8000/sessions/8 \
  -H "Authorization: Bearer YOUR_TOKEN"
```

#### Завершить сессию

```bash
curl -X POST http://localhost:8000/sessions/8/complete \
  -H "Authorization: Bearer YOUR_TOKEN"
```

---

### 4. Добавление подходов

#### Добавить подход в активную сессию

```bash
curl -X POST http://localhost:8000/sessions/8/sets \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "exercise_name": "Жим лёжа",
    "weight_kg": 80.0,
    "reps": 8,
    "rpe": 7.5
  }'
```

**Ответ:**
```json
{
  "id": 123,
  "workout_id": 8,
  "exercise_id": 1,
  "exercise_name": "Жим лёжа",
  "set_number": 1,
  "weight_kg": 80.0,
  "reps": 8,
  "rpe": 7.5
}
```

#### Добавить несколько подходов (пример скрипта)

```bash
#!/bin/bash
SESSION_ID=8

# Жим лёжа: 4 подхода
for i in 8 8 7 6; do
  curl -X POST http://localhost:8000/sessions/$SESSION_ID/sets \
    -H "Content-Type: application/json" \
    -H "Authorization: Bearer YOUR_TOKEN" \
    -d "{\"exercise_name\": \"Жим лёжа\", \"weight_kg\": 80.0, \"reps\": $i}" \
    --silent | jq '.set_number, .reps'
done

# Жим гантелей на наклонной
for i in 10 9 8; do
  curl -X POST http://localhost:8000/sessions/$SESSION_ID/sets \
    -H "Content-Type: application/json" \
    -H "Authorization: Bearer YOUR_TOKEN" \
    -d "{\"exercise_name\": \"Жим на наклонной скамье\", \"weight_kg\": 30.0, \"reps\": $i}" \
    --silent | jq '.set_number, .reps'
done
```

#### Получить все подходы сессии

```bash
curl http://localhost:8000/sessions/8/sets \
  -H "Authorization: Bearer YOUR_TOKEN"
```

**Ответ:**
```json
[
  {
    "id": 123,
    "workout_id": 8,
    "exercise_id": 1,
    "exercise_name": "Жим лёжа",
    "set_number": 1,
    "weight_kg": 80.0,
    "reps": 8,
    "rpe": 7.5
  },
  {
    "id": 124,
    "workout_id": 8,
    "exercise_id": 1,
    "exercise_name": "Жим лёжа",
    "set_number": 2,
    "weight_kg": 80.0,
    "reps": 8,
    "rpe": null
  }
]
```

---

### 5. Прогрессия нагрузок (умные рекомендации)

#### Получить рекомендацию по упражнению

```bash
curl -X POST http://localhost:8000/progression/Жим%20лёжа \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "reps_list": [8, 8, 7, 6],
    "weight_kg": 80.0,
    "target_reps_min": 6,
    "target_reps_max": 10
  }'
```

**Ответ — случай 1 (есть просадка):**
```json
{
  "verdict": "keep_weight",
  "next_weight": 80.0,
  "current_weight": 80.0,
  "target_reps_range": "6-10",
  "reason": "Повторения просели на 2 (с 8 до 6). Оставь 80 кг и выровняй подходы — стабильность важнее."
}
```

**Ответ — случай 2 (стабильно, можно повышать):**
```json
{
  "verdict": "increase_weight",
  "next_weight": 82.5,
  "current_weight": 80.0,
  "target_reps_range": "6-10",
  "reason": "Подходы стабильны (8-9) и в целевом диапазоне. В следующий раз попробуй 82.5 кг."
}
```

**Ответ — случай 3 (первая тренировка):**
```json
{
  "verdict": "first_time",
  "next_weight": null,
  "current_weight": 80.0,
  "target_reps_range": "6-10",
  "reason": "Первая тренировка. В следующий раз старайся держаться в диапазоне 6-10 повторений."
}
```

**Ответ — случай 4 (застой, нужна разгрузка):**
```json
{
  "verdict": "deload",
  "next_weight": 72.0,
  "current_weight": 80.0,
  "target_reps_range": "6-10",
  "reason": "Застой: 80 кг держится 4 тренировок без роста. Сделай разгрузку до 72 кг на 1-2 недели, потом возвращайся."
}
```

---

### 6. Метрики и история

#### Последние метрики атлета

```bash
curl "http://localhost:8000/metrics?athlete_id=4&limit=10" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

**Ответ:**
```json
[
  {
    "id": 123,
    "workout_id": 8,
    "athlete_id": 4,
    "workout_date": "2026-12-03T13:17:00+05:00",
    "exercise_id": 1,
    "exercise_name": "Жим лёжа",
    "set_number": 1,
    "weight_kg": 80.0,
    "reps": 8,
    "rpe": 7.5,
    "tonnage": 640.0,
    "est_1rm": 101.33,
    "prev_weight_kg": 77.5
  }
]
```

---

### 7. Health check

```bash
curl http://localhost:8000/health
```

**Ответ:**
```json
{
  "status": "ok",
  "service": "gym-tracker"
}
```

### 8. Тренировочные циклы и цели

#### Создать цикл

```bash
curl -X POST http://localhost:8000/cycles \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "athlete_id": 4,
    "title": "Силовой цикл — зима 2026",
    "starts_on": "2026-12-01",
    "ends_on": "2027-02-28",
    "notes": "Фокус на базовых упражнениях"
  }'
```

**Права:** создавать циклы могут только trainer (своему атлету) и admin. Атлет цикл создать не может.

**Ответ:**
```json
{
  "id": 1,
  "athlete_id": 4,
  "trainer_id": 2,
  "title": "Силовой цикл — зима 2026",
  "starts_on": "2026-12-01",
  "ends_on": "2027-02-28",
  "notes": "Фокус на базовых упражнениях"
}
```

#### Список циклов

```bash
# trainer — все свои циклы (необязательно фильтр по атлету)
curl http://localhost:8000/cycles \
  -H "Authorization: Bearer YOUR_TOKEN"
curl "http://localhost:8000/cycles?athlete_id=4" \
  -H "Authorization: Bearer YOUR_TOKEN"

# athlete/admin — athlete_id обязателен
curl "http://localhost:8000/cycles?athlete_id=4" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

#### Добавить цель в цикл и посмотреть цели

```bash
curl -X POST http://localhost:8000/cycles/1/targets \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "exercise_id": 1,
    "target_weight": 100.0,
    "target_reps": 5,
    "target_sets": 5,
    "recommendation": "Отдых 3-4 минуты между подходами"
  }'

curl http://localhost:8000/cycles/1/targets \
  -H "Authorization: Bearer YOUR_TOKEN"
```

**Права:** цели может добавлять только тренер — владелец цикла (или admin). Атлету это запрещено. Чужой тренер не может читать и менять цикл другого тренера.

#### План vs факт по циклу

```bash
curl http://localhost:8000/cycles/1/plan-vs-fact \
  -H "Authorization: Bearer YOUR_TOKEN"
```

Сравнение целей цикла с фактическими завершёнными тренировками. Учитываются только завершённые сессии, явно привязанные к этому циклу через `workouts.cycle_id`. При создании сессии передайте `cycle_id`; цикл должен принадлежать тому же атлету.

**Ответ:**
```json
[
  {
    "cycle_id": 1,
    "exercise_id": 1,
    "exercise_name": "Жим лёжа",
    "target_weight": 100.0,
    "target_reps": 5,
    "target_sets": 5,
    "fact_workouts": 6,
    "fact_total_sets": 24,
    "fact_max_weight": 95.0,
    "fact_max_reps": 6,
    "fact_best_est_1rm": 114.0,
    "fact_avg_weight": 88.5,
    "weight_progress_pct": 95.0
  }
]
```

`weight_progress_pct` — `fact_max_weight / target_weight * 100` (null, если факта ещё нет).

---

## Права доступа (Permissions)

API использует модуль `core/permissions.py` для проверки прав:

### Athlete (атлет)
- ✅ Создавать и просматривать свои сессии
- ✅ Добавлять подходы в свои сессии
- ✅ Получать рекомендации по прогрессии
- ✅ Просматривать свои метрики
- ❌ Просматривать данные других атлетов

### Trainer (тренер)
- ✅ Регистрировать новых атлетов
- ✅ Назначать себе атлетов
- ✅ Просматривать данные своих атлетов
- ✅ Создавать тренировочные циклы для своих атлетов
- ❌ Просматривать данные чужих атлетов

### Admin (администратор)
- ✅ Всё, что может trainer
- ✅ Регистрировать тренеров и админов
- ✅ Просматривать данные всех пользователей
- ✅ Управлять справочниками упражнений

---

## Сквозной сценарий (Demo Flow)

```bash
# 0. Войти тренером и сохранить токен
TOKEN=$(curl -s -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"trainer_ivan","password":"YOUR_PASSWORD"}' | jq -r .access_token)

# 1. Регистрация нового атлета (от имени тренера; пароль обязателен, минимум 8 символов)
curl -X POST http://localhost:8000/users/register \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"username": "demo_athlete", "full_name": "Демо Атлет", "role": "athlete", "password": "YOUR_PASSWORD"}'

# 2. Привязать атлета к тренеру (trainer_id=2, новый атлет получит id=8)
curl -X POST http://localhost:8000/trainers/2/athletes/8 \
  -H "Authorization: Bearer $TOKEN"

# 3. Создать тренировочную сессию
curl -X POST http://localhost:8000/sessions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"athlete_id": 8, "notes": "Первая тренировка — ноги"}'
# Получим session_id=9

# 4. Добавить подходы: Приседания
curl -X POST http://localhost:8000/sessions/9/sets \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"exercise_name": "Приседания со штангой", "weight_kg": 100.0, "reps": 5}'

curl -X POST http://localhost:8000/sessions/9/sets \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"exercise_name": "Приседания со штангой", "weight_kg": 100.0, "reps": 5}'

curl -X POST http://localhost:8000/sessions/9/sets \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"exercise_name": "Приседания со штангой", "weight_kg": 100.0, "reps": 4}'

# 5. Завершить сессию
curl -X POST http://localhost:8000/sessions/9/complete \
  -H "Authorization: Bearer $TOKEN"

# 6. Получить рекомендацию по прогрессии
curl -X POST http://localhost:8000/progression/Приседания%20со%20штангой \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"reps_list": [5, 5, 4], "weight_kg": 100.0, "target_reps_min": 3, "target_reps_max": 5}'
# Вердикт: keep_weight (просадка на последнем подходе)

# 7. Просмотр метрик
curl "http://localhost:8000/metrics?athlete_id=8&limit=5" \
  -H "Authorization: Bearer $TOKEN"
```

---

## Ограничения и аутентификация

Пароль проверяется по PBKDF2-хэшу, а JWT подписывается секретом `JWT_SECRET`. Старым пользователям нужно задать пароль через `python3 set_password.py`. JWT является аутентификацией API, но перед публикацией сервиса нужны HTTPS и защищённое хранение секрета.

CLI — отдельная локальная программа: она обращается к БД напрямую без JWT, а ID атлета задаётся переменной `GYM_TRACKER_ATHLETE_ID`. Это настройка тестового запуска для консоли, а не аутентификация пользователя.

## Следующие шаги

- [x] Добавить JWT-аутентификацию и вход по паролю (проверено на отдельной тестовой базе)
- [x] Проверить на отдельной PostgreSQL-базе эндпойнты `training_cycles` и `training_targets`
- [x] Проверить на отдельной PostgreSQL-базе план-факт по циклу (`GET /cycles/{cycle_id}/plan-vs-fact`)
- [ ] Добавить аналитику: графики прогресса, сводки по циклам
- [ ] Написать юнит-тесты для `ProgressionEngine`
- [ ] Добавить WebSocket для real-time обновлений
- [ ] Создать мобильное приложение или PWA

---

## Контакты и поддержка

Проект: https://github.com/asubajzangir-web/gym-tracker
