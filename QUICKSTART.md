# Быстрый старт — Gym Tracker API

## 1. Запустить API (в отдельном терминале)

```bash
cd ~/Desktop/gym_tracker
python3 api.py
```

API запустится на `http://localhost:8000`

Swagger UI: `http://localhost:8000/docs`

---

## 2. Запустить тестовый сценарий

В другом терминале:

```bash
cd ~/Desktop/gym_tracker
./test_api.sh
```

Скрипт выполнит:
1. Health check
2. Получение информации о текущем пользователе
3. Создание тренировочной сессии
4. Добавление подходов (Жим лёжа + Жим гантелей)
5. Просмотр всех подходов
6. **Получение рекомендации по прогрессии**
7. Завершение сессии
8. Просмотр последних метрик

---

## 3. Быстрые curl-команды

### Создать сессию
```bash
curl -X POST http://localhost:8000/sessions \
  -H "Content-Type: application/json" \
  -d '{"athlete_id": 4, "notes": "Грудь"}'
```

### Добавить подход
```bash
curl -X POST http://localhost:8000/sessions/1/sets \
  -H "Content-Type: application/json" \
  -d '{"exercise_name": "Жим лёжа", "weight_kg": 80, "reps": 8}'
```

### Получить рекомендацию по прогрессии
```bash
curl -X POST http://localhost:8000/progression/Жим%20лёжа \
  -H "Content-Type: application/json" \
  -d '{"reps_list": [8,8,7], "weight_kg": 80, "target_reps_min": 6, "target_reps_max": 10}'
```

### Метрики атлета
```bash
curl "http://localhost:8000/metrics?athlete_id=4&limit=5"
```

---

## 4. Swagger UI (рекомендуется)

Откройте в браузере: `http://localhost:8000/docs`

Там можно протестировать все эндпойнты интерактивно.

---

## Полная документация

См. [`API_DOCS.md`](API_DOCS.md) — все эндпойнты, примеры, сценарии.
