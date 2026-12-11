# REST API Endpoints Overview — Gym Tracker

## 📋 Справочник эндпойнтов

### Health & Status
```
GET /health
  → {"status": "ok", "service": "gym-tracker"}
```

### Вход и токен
```
POST /auth/login
  ← {username, password}
  → {access_token, token_type, expires_in}

Все маршруты, кроме /health и /auth/login, требуют заголовок
Authorization: Bearer <access_token>.
```

---

## 👤 Пользователи (Users)

### Текущий пользователь
```
GET /users/me
  → {id, username, full_name, role}
```

### Регистрация нового пользователя
```
POST /users/register
  ← {username, full_name, role: "athlete"|"trainer"|"admin", password}
  → {id, username, full_name, role}
  
  Права:
  - admin: может регистрировать любые роли
  - trainer: может регистрировать только athlete
  - athlete: не может регистрировать других
```

### Список пользователей (admin)
```
GET /users?role=athlete|trainer|admin
  → [{id, username, full_name, role}, ...]
  
  Права: только admin
```

---

## 🤝 Связи Тренер ↔ Атлет

### Привязать атлета к тренеру
```
POST /trainers/{trainer_id}/athletes/{athlete_id}
  → {"message": "Атлет X назначен тренеру Y"}
  
  Права: admin или сам trainer
```

### Список атлетов тренера
```
GET /trainers/{trainer_id}/athletes
  → [{id, username, full_name, role}, ...]
  
  Права: admin или сам trainer
```

---

## 🏋️ Тренировочные сессии (Sessions)

### Создать новую сессию
```
POST /sessions
  ← {athlete_id, notes?, cycle_id?}
  → {id, athlete_id, workout_date, status: "in_progress", notes, cycle_id}
  
  Права: 
  - athlete: создаёт себе
  - trainer: создаёт своим атлетам
  - admin: создаёт всем

  cycle_id необязателен; если передан, цикл должен существовать и принадлежать тому же атлету.
```

### Список сессий атлета
```
GET /sessions?athlete_id=X&limit=20&status=in_progress|completed|cancelled
  → [{id, athlete_id, workout_date, status, notes, cycle_id}, ...]
  
  Права: проверяется athlete_id
```

### Детали конкретной сессии
```
GET /sessions/{session_id}
  → {id, athlete_id, workout_date, status, notes, cycle_id}
  
  Права: проверяется athlete_id
```

### Завершить сессию
```
POST /sessions/{session_id}/complete
  → {"message": "Сессия X завершена"}
  
  Права: только athlete, которому принадлежит сессия
```

---

## 💪 Подходы (Sets)

### Добавить подход в сессию
```
POST /sessions/{session_id}/sets
  ← {exercise_name, weight_kg, reps, rpe?}
  → {id, workout_id, exercise_id, exercise_name, set_number, weight_kg, reps, rpe}
  
  Права: только athlete, которому принадлежит сессия
  
  Автоматически:
  - Создаёт/находит упражнение
  - Определяет номер подхода
  - Вычисляет тоннаж и 1RM (в view)
```

### Все подходы сессии
```
GET /sessions/{session_id}/sets
  → [{id, workout_id, exercise_id, exercise_name, set_number, weight_kg, reps, rpe}, ...]
  
  Права: проверяется athlete_id сессии
```

---

---

## 🔄 Тренировочные циклы и цели (Cycles)

### Создать цикл
```
POST /cycles
  ← {athlete_id, title, starts_on: "YYYY-MM-DD", ends_on: "YYYY-MM-DD", notes?}
  → {id, athlete_id, trainer_id, title, starts_on, ends_on, notes}

  Права: trainer (своему атлету) или admin. Атлет цикл создать не может.
```

### Список циклов
```
GET /cycles?athlete_id=X&limit=20
  → [{id, athlete_id, trainer_id, title, starts_on, ends_on, notes}, ...]

  Права: trainer — свои циклы (athlete_id необязателен, работает как фильтр);
         athlete/admin — athlete_id обязателен, проверяется доступ к атлету
```

### Детали цикла
```
GET /cycles/{cycle_id}
  → {id, athlete_id, trainer_id, title, starts_on, ends_on, notes}

  Права: admin; тренер-владелец цикла; сам атлет. Чужой тренер — 403.
```

### Добавить цель в цикл
```
POST /cycles/{cycle_id}/targets
  ← {exercise_id, target_weight, target_reps, target_sets, recommendation?}
  → {id, cycle_id, exercise_id, target_weight, target_reps, target_sets, recommendation}

  Права: тренер-владелец цикла или admin. Атлету запрещено.
```

### Список целей цикла
```
GET /cycles/{cycle_id}/targets
  → [{id, cycle_id, exercise_id, target_weight, target_reps, target_sets, recommendation}, ...]
```

### План vs факт по циклу
```
GET /cycles/{cycle_id}/plan-vs-fact
  → [{cycle_id, exercise_id, exercise_name,
      target_weight, target_reps, target_sets,
      fact_workouts, fact_total_sets, fact_max_weight, fact_max_reps,
      fact_best_est_1rm, fact_avg_weight, weight_progress_pct}, ...]

  Факт — только завершённые тренировки, явно привязанные к циклу через
  workouts.cycle_id. При создании сессии передайте cycle_id.
  weight_progress_pct = fact_max_weight / target_weight * 100 (null без факта).
```

---

## 🚀 Прогрессия нагрузок (Progression)

### Получить рекомендацию по прогрессии
```
POST /progression/{exercise_name}
  ← {
      reps_list: [8, 8, 7],           // только что выполненные подходы
      weight_kg: 80.0,                 // текущий вес
      target_reps_min: 6,              // целевой минимум
      target_reps_max: 10              // целевой максимум
    }
  → {
      verdict: "increase_weight" | "keep_weight" | "deload" | "first_time",
      next_weight: 82.5,               // рекомендуемый вес (если applicable)
      current_weight: 80.0,
      target_reps_range: "6-10",
      reason: "Подходы стабильны (8-9) и в целевом диапазоне. 
               В следующий раз попробуй 82.5 кг."
    }
  
  Права: только athlete (для своих данных)
  
  Логика ProgressionEngine:
  - first_time: нет истории по упражнению
  - keep_weight: есть просадка (разброс ≥2 повторения)
  - increase_weight: стабильные подходы в целевом диапазоне
  - deload: застой 3+ тренировок без прогресса
```

---

## 📊 Метрики (Metrics)

### Последние метрики атлета
```
GET /metrics?athlete_id=X&limit=10
  → [{
      id, workout_id, athlete_id, workout_date,
      exercise_id, exercise_name, set_number,
      weight_kg, reps, rpe,
      tonnage,                   // вес × повторения
      est_1rm,                   // оценочный 1RM (Эпли)
      prev_weight_kg            // вес в предыдущей тренировке
    }, ...]
  
  Права: проверяется athlete_id
```

---

## 🔐 Права доступа (Permissions)

### Athlete (атлет)
- ✅ Создавать и просматривать свои сессии
- ✅ Добавлять подходы в свои сессии
- ✅ Получать рекомендации по прогрессии для себя
- ✅ Просматривать свои метрики
- ✅ Просматривать свои циклы и план-факт
- ❌ Создавать циклы и цели
- ❌ Просматривать данные других атлетов

### Trainer (тренер)
- ✅ Регистрировать новых атлетов
- ✅ Назначать себе атлетов
- ✅ Просматривать данные своих атлетов
- ✅ Создавать сессии для своих атлетов
- ✅ Создавать циклы и цели для своих атлетов (только свои циклы)
- ❌ Просматривать и менять циклы других тренеров
- ❌ Просматривать данные чужих атлетов

### Admin (администратор)
- ✅ Всё, что может trainer
- ✅ Регистрировать тренеров и админов
- ✅ Просматривать данные всех пользователей
- ❌ Прямой доступ — управление через эндпойнты

---

Защищённые маршруты требуют JWT из `/auth/login`. Пароли хранятся как PBKDF2-хэши; роль загружается из БД при каждом запросе.

---

## 🧪 Тестовые пользователи (seed data)

```
id=1 | admin            | admin     | Системный Администратор
id=2 | trainer_ivan     | trainer   | Иван Петров
id=3 | trainer_maria    | trainer   | Мария Сидорова
id=4 | athlete_alex     | athlete   | Алексей Иванов (подопечный trainer_ivan)
id=5 | athlete_dmitry   | athlete   | Дмитрий Смирнов (подопечный trainer_ivan)
id=6 | athlete_anna     | athlete   | Анна Козлова (подопечная trainer_maria)
```

Порядок ID — для чистой базы после `docs/schema.sql` и `docs/seed_data.sql`; в уже существующей БД проверяй ID по таблице `users`.

**Связи:**
- trainer_ivan (id=2) → athlete_alex (id=4), athlete_dmitry (id=5)
- trainer_maria (id=3) → athlete_anna (id=6)

---

## 📡 Примеры запросов

### Сквозной сценарий

```bash
# 0. Войти и сохранить токен
TOKEN=$(curl -s -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"athlete_alex","password":"YOUR_PASSWORD"}' | jq -r .access_token)

# 1. Создать сессию
curl -X POST http://localhost:8000/sessions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"athlete_id": 5, "notes": "Грудь и трицепс"}'
# → session_id = 123

# 2. Добавить подходы
curl -X POST http://localhost:8000/sessions/123/sets \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"exercise_name": "Жим лёжа", "weight_kg": 80, "reps": 8}'

curl -X POST http://localhost:8000/sessions/123/sets \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"exercise_name": "Жим лёжа", "weight_kg": 80, "reps": 8}'

curl -X POST http://localhost:8000/sessions/123/sets \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"exercise_name": "Жим лёжа", "weight_kg": 80, "reps": 7}'

# 3. Получить рекомендацию
curl -X POST http://localhost:8000/progression/Жим%20лёжа \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"reps_list": [8,8,7], "weight_kg": 80, "target_reps_min": 6, "target_reps_max": 10}'

# 4. Завершить сессию
curl -X POST http://localhost:8000/sessions/123/complete \
  -H "Authorization: Bearer $TOKEN"

# 5. Посмотреть метрики
curl "http://localhost:8000/metrics?athlete_id=5&limit=5" \
  -H "Authorization: Bearer $TOKEN"
```

---

## 🚀 Запуск

```bash
# 1. Установить зависимости
pip install -r requirements.txt

# 2. Задать секрет JWT (не менее 32 символов) и пароли seed-пользователям
export JWT_SECRET="$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')"
python3 set_password.py

# 3. Запустить API
python3 api.py

# 4. Открыть Swagger UI: http://localhost:8000/docs (Authorize → вставить access_token)

# 5. Или запустить тестовый сценарий (нужен пользователь с ролью athlete)
export API_USERNAME=athlete_alex
export API_PASSWORD='your-athlete-password'
./test_api.sh
```

---

## 📚 Больше информации

- **Полная документация:** [`API_DOCS.md`](API_DOCS.md)
- **Быстрый старт:** [`QUICKSTART.md`](QUICKSTART.md)
- **README:** [`README.md`](README.md)
- **GitHub:** https://github.com/asubajzangir-web/gym-tracker

