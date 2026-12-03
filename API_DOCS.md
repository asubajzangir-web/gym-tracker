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

### 1. Регистрация и пользователи

#### Информация о текущем пользователе

```bash
curl http://localhost:8000/users/me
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
  -d '{
    "username": "athlete_new",
    "full_name": "Новый Атлет",
    "role": "athlete"
  }'
```

#### Список всех пользователей (admin)

```bash
curl http://localhost:8000/users
```

#### Список только атлетов

```bash
curl http://localhost:8000/users?role=athlete
```

---

### 2. Привязка атлета к тренеру

#### Назначить атлета тренеру

```bash
curl -X POST http://localhost:8000/trainers/2/athletes/4
```

**Ответ:**
```json
{
  "message": "Атлет 4 назначен тренеру 2"
}
```

#### Список атлетов конкретного тренера

```bash
curl http://localhost:8000/trainers/2/athletes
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
  -d '{
    "athlete_id": 4,
    "notes": "Тренировка груди и трицепса"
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
  "cycle_id": null
}
```

#### Список сессий конкретного атлета

```bash
# Все сессии (последние 20)
curl http://localhost:8000/sessions?athlete_id=4

# Только активные (in_progress)
curl http://localhost:8000/sessions?athlete_id=4&status=in_progress

# Только завершённые, лимит 10
curl http://localhost:8000/sessions?athlete_id=4&status=completed&limit=10
```

#### Детали конкретной сессии

```bash
curl http://localhost:8000/sessions/8
```

#### Завершить сессию

```bash
curl -X POST http://localhost:8000/sessions/8/complete
```

---

### 4. Добавление подходов

#### Добавить подход в активную сессию

```bash
curl -X POST http://localhost:8000/sessions/8/sets \
  -H "Content-Type: application/json" \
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
    -d "{\"exercise_name\": \"Жим лёжа\", \"weight_kg\": 80.0, \"reps\": $i}" \
    --silent | jq '.set_number, .reps'
done

# Жим гантелей на наклонной
for i in 10 9 8; do
  curl -X POST http://localhost:8000/sessions/$SESSION_ID/sets \
    -H "Content-Type: application/json" \
    -d "{\"exercise_name\": \"Жим на наклонной скамье\", \"weight_kg\": 30.0, \"reps\": $i}" \
    --silent | jq '.set_number, .reps'
done
```

#### Получить все подходы сессии

```bash
curl http://localhost:8000/sessions/8/sets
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
curl http://localhost:8000/metrics?athlete_id=4&limit=10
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
# 1. Регистрация нового атлета (от имени тренера)
curl -X POST http://localhost:8000/users/register \
  -H "Content-Type: application/json" \
  -d '{"username": "demo_athlete", "full_name": "Демо Атлет", "role": "athlete"}'

# 2. Привязать атлета к тренеру (trainer_id=2, новый атлет получит id=8)
curl -X POST http://localhost:8000/trainers/2/athletes/8

# 3. Создать тренировочную сессию
curl -X POST http://localhost:8000/sessions \
  -H "Content-Type: application/json" \
  -d '{"athlete_id": 8, "notes": "Первая тренировка — ноги"}'
# Получим session_id=9

# 4. Добавить подходы: Приседания
curl -X POST http://localhost:8000/sessions/9/sets \
  -H "Content-Type: application/json" \
  -d '{"exercise_name": "Приседания со штангой", "weight_kg": 100.0, "reps": 5}'

curl -X POST http://localhost:8000/sessions/9/sets \
  -H "Content-Type: application/json" \
  -d '{"exercise_name": "Приседания со штангой", "weight_kg": 100.0, "reps": 5}'

curl -X POST http://localhost:8000/sessions/9/sets \
  -H "Content-Type: application/json" \
  -d '{"exercise_name": "Приседания со штангой", "weight_kg": 100.0, "reps": 4}'

# 5. Завершить сессию
curl -X POST http://localhost:8000/sessions/9/complete

# 6. Получить рекомендацию по прогрессии
curl -X POST http://localhost:8000/progression/Приседания%20со%20штангой \
  -H "Content-Type: application/json" \
  -d '{"reps_list": [5, 5, 4], "weight_kg": 100.0, "target_reps_min": 3, "target_reps_max": 5}'
# Вердикт: keep_weight (просадка на последнем подходе)

# 7. Просмотр метрик
curl http://localhost:8000/metrics?athlete_id=8&limit=5
```

---

## Следующие шаги

- [ ] Добавить JWT-аутентификацию (сейчас используется заглушка `get_current_user_id()`)
- [ ] Реализовать эндпойнты для `training_cycles` и `training_targets`
- [ ] Добавить аналитику: графики прогресса, сводки по циклам
- [ ] Написать юнит-тесты для `ProgressionEngine`
- [ ] Добавить WebSocket для real-time обновлений
- [ ] Создать мобильное приложение или PWA

---

## Контакты и поддержка

Проект: https://github.com/asubajzangir-web/gym-tracker
