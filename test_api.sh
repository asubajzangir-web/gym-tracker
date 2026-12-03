#!/bin/bash
# Быстрый тест API — создание сессии и получение рекомендации по прогрессии

set -e

API_URL="http://localhost:8000"
ATHLETE_ID=4  # athlete_alex из seed_data.sql

echo "=== Gym Tracker API — Quick Test ==="
echo

# 1. Health check
echo "1. Health check..."
curl -s $API_URL/health | jq .
echo

# 2. Информация о пользователе
echo "2. Текущий пользователь..."
curl -s $API_URL/users/me | jq .
echo

# 3. Создать тренировочную сессию
echo "3. Создаём новую тренировочную сессию..."
SESSION=$(curl -s -X POST $API_URL/sessions \
  -H "Content-Type: application/json" \
  -d "{\"athlete_id\": $ATHLETE_ID, \"notes\": \"Тестовая тренировка — грудь\"}")
SESSION_ID=$(echo $SESSION | jq -r .id)
echo "Создана сессия #$SESSION_ID"
echo $SESSION | jq .
echo

# 4. Добавить подходы: Жим лёжа
echo "4. Добавляем подходы (Жим лёжа 80 кг)..."
for REPS in 8 8 7 6; do
  curl -s -X POST $API_URL/sessions/$SESSION_ID/sets \
    -H "Content-Type: application/json" \
    -d "{\"exercise_name\": \"Жим лёжа\", \"weight_kg\": 80.0, \"reps\": $REPS}" \
    | jq -c '{set_number, weight_kg, reps}'
done
echo

# 5. Добавить подходы: Жим гантелей
echo "5. Добавляем подходы (Жим гантелей лёжа 30 кг)..."
for REPS in 10 9 8; do
  curl -s -X POST $API_URL/sessions/$SESSION_ID/sets \
    -H "Content-Type: application/json" \
    -d "{\"exercise_name\": \"Жим гантелей лёжа\", \"weight_kg\": 30.0, \"reps\": $REPS}" \
    | jq -c '{set_number, weight_kg, reps}'
done
echo

# 6. Просмотр всех подходов сессии
echo "6. Все подходы сессии #$SESSION_ID:"
curl -s $API_URL/sessions/$SESSION_ID/sets | jq -c '.[] | {exercise_name, set_number, weight_kg, reps}'
echo

# 7. Получить рекомендацию по прогрессии (Жим лёжа)
echo "7. Рекомендация по прогрессии (Жим лёжа)..."
curl -s -X POST $API_URL/progression/Жим%20лёжа \
  -H "Content-Type: application/json" \
  -d '{
    "reps_list": [8, 8, 7, 6],
    "weight_kg": 80.0,
    "target_reps_min": 6,
    "target_reps_max": 10
  }' | jq .
echo

# 8. Завершить сессию
echo "8. Завершаем сессию #$SESSION_ID..."
curl -s -X POST $API_URL/sessions/$SESSION_ID/complete | jq .
echo

# 9. Последние метрики атлета
echo "9. Последние метрики (athlete_id=$ATHLETE_ID, limit=5):"
curl -s "$API_URL/metrics?athlete_id=$ATHLETE_ID&limit=5" \
  | jq -c '.[] | {workout_date, exercise_name, weight_kg, reps, tonnage, est_1rm}'
echo

echo "=== Тест завершён! ==="
