# REST API Endpoints Overview — Gym Tracker

## 📋 Справочник эндпойнтов

### Health & Status
```
GET /health
  → {"status": "ok", "service": "gym-tracker"}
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
  ← {username, full_name, role: "athlete"|"trainer"|"admin"}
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
  ← {athlete_id, notes?}
  → {id, athlete_id, workout_date, status: "in_progress", notes, cycle_id}
  
  Права: 
  - athlete: создаёт себе
  - trainer: создаёт своим атлетам
  - admin: создаёт всем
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
- ❌ Просматривать данные других атлетов

### Trainer (тренер)
- ✅ Регистрировать новых атлетов
- ✅ Назначать себе атлетов
- ✅ Просматривать данные своих атлетов
- ✅ Создавать сессии для своих атлетов
- ❌ Просматривать данные чужих атлетов

### Admin (администратор)
- ✅ Всё, что может trainer
- ✅ Регистрировать тренеров и админов
- ✅ Просматривать данные всех пользователей
- ❌ Прямой доступ — управление через эндпойнты

---

## 🧪 Тестовые пользователи (seed data)

```
id=1 | dev              | athlete   | Тестовый разработчик (legacy)
id=2 | admin            | admin     | Системный Администратор
id=3 | trainer_ivan     | trainer   | Иван Петров
id=4 | trainer_maria    | trainer   | Мария Сидорова
id=5 | athlete_alex     | athlete   | Алексей Иванов (подопечный trainer_ivan)
id=6 | athlete_dmitry   | athlete   | Дмитрий Смирнов (подопечный trainer_ivan)
id=7 | athlete_anna     | athlete   | Анна Козлова (подопечная trainer_maria)
```

**Связи:**
- trainer_ivan (id=3) → athlete_alex (id=5), athlete_dmitry (id=6)
- trainer_maria (id=4) → athlete_anna (id=7)

---

## 📡 Примеры запросов

### Сквозной сценарий

```bash
# 1. Создать сессию
curl -X POST http://localhost:8000/sessions \
  -H "Content-Type: application/json" \
  -d '{"athlete_id": 5, "notes": "Грудь и трицепс"}'
# → session_id = 123

# 2. Добавить подходы
curl -X POST http://localhost:8000/sessions/123/sets \
  -H "Content-Type: application/json" \
  -d '{"exercise_name": "Жим лёжа", "weight_kg": 80, "reps": 8}'

curl -X POST http://localhost:8000/sessions/123/sets \
  -H "Content-Type: application/json" \
  -d '{"exercise_name": "Жим лёжа", "weight_kg": 80, "reps": 8}'

curl -X POST http://localhost:8000/sessions/123/sets \
  -H "Content-Type: application/json" \
  -d '{"exercise_name": "Жим лёжа", "weight_kg": 80, "reps": 7}'

# 3. Получить рекомендацию
curl -X POST http://localhost:8000/progression/Жим%20лёжа \
  -H "Content-Type: application/json" \
  -d '{"reps_list": [8,8,7], "weight_kg": 80, "target_reps_min": 6, "target_reps_max": 10}'

# 4. Завершить сессию
curl -X POST http://localhost:8000/sessions/123/complete

# 5. Посмотреть метрики
curl http://localhost:8000/metrics?athlete_id=5&limit=5
```

---

## 🚀 Запуск

```bash
# 1. Установить зависимости
pip install -r requirements.txt

# 2. Запустить API
python3 api.py

# 3. Открыть Swagger UI
# http://localhost:8000/docs

# 4. Или запустить тестовый сценарий
./test_api.sh
```

---

## 📚 Больше информации

- **Полная документация:** [`API_DOCS.md`](API_DOCS.md)
- **Быстрый старт:** [`QUICKSTART.md`](QUICKSTART.md)
- **README:** [`README.md`](README.md)
- **GitHub:** https://github.com/asubajzangir-web/gym-tracker

