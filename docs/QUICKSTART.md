# Быстрый старт — Gym Tracker API

## 1. Настроить вход и запустить API

Перед первым запуском примени схему или миграции из раздела 4. Для пользователя из seed-данных задай свой пароль командой `python3 set_password.py`.

```bash
cd ~/Desktop/gym_tracker
export JWT_SECRET="$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')"
python3 api.py
```

API запустится на `http://localhost:8000`

Swagger UI: `http://localhost:8000/docs`

Для локальной консольной программы укажи ID атлета из таблицы `users`: `GYM_TRACKER_ATHLETE_ID=4 python3 cli.py`. CLI обращается к БД напрямую без JWT; это только настройка тестового запуска, а не аутентификация пользователя.

---

## 2. Запустить тестовый сценарий

В другом терминале:

```bash
cd ~/Desktop/gym_tracker
export API_USERNAME=athlete_alex
export API_PASSWORD='your-athlete-password'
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
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{"athlete_id": 4, "notes": "Грудь"}'
```

### Добавить подход
```bash
curl -X POST http://localhost:8000/sessions/1/sets \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{"exercise_name": "Жим лёжа", "weight_kg": 80, "reps": 8}'
```

### Получить рекомендацию по прогрессии
```bash
curl -X POST http://localhost:8000/progression/Жим%20лёжа \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{"reps_list": [8,8,7], "weight_kg": 80, "target_reps_min": 6, "target_reps_max": 10}'
```

### Метрики атлета
```bash
curl "http://localhost:8000/metrics?athlete_id=4&limit=5" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### Циклы и план-факт
```bash
curl "http://localhost:8000/cycles?athlete_id=4" \
  -H "Authorization: Bearer YOUR_TOKEN"
curl http://localhost:8000/cycles/1/plan-vs-fact \
  -H "Authorization: Bearer YOUR_TOKEN"
```

Защищённые API-запросы требуют JWT. Для старого пользователя сначала задай пароль:

```bash
python3 set_password.py
```

Затем получи токен; передавай его в защищённые запросы как `Authorization: Bearer <access_token>`:

```bash
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"YOUR_USERNAME","password":"YOUR_PASSWORD"}'
```

---

## 4. Первичная настройка базы

Свежая база:

```bash
createdb -U postgres gym_tracker
psql -U postgres -d gym_tracker -f docs/schema.sql
psql -U postgres -d gym_tracker -f docs/seed_data.sql
```

> ⚠️ `docs/schema.sql` удаляет таблицы (`DROP TABLE ... CASCADE`) — не запускайте его на существующей базе с данными. Для уже созданной базы применяйте миграции:

```bash
psql -U postgres -d YOUR_DATABASE -f docs/migration_001_trainer_rename.sql
psql -U postgres -d YOUR_DATABASE -f docs/migration_002_fix_prev_weight.sql
psql -U postgres -d YOUR_DATABASE -f docs/migration_003_add_password_auth.sql
```

После миграции установи пароли пользователям командой `python3 set_password.py`. В чистой базе поле для хэша уже создаётся схемой.

---

## 5. Swagger UI (рекомендуется)

Откройте в браузере: `http://localhost:8000/docs`

Там можно протестировать все эндпойнты интерактивно.

---

## Полная документация

См. [`API_DOCS.md`](API_DOCS.md) — все эндпойнты, примеры, сценарии.
