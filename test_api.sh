#!/bin/bash

set -e
set -o pipefail

API_URL="${API_URL:-http://localhost:8000}"

if [ -z "$API_USERNAME" ] || [ -z "$API_PASSWORD" ]; then
  echo "Укажите API_USERNAME и API_PASSWORD" >&2
  exit 1
fi

LOGIN_BODY=$(jq -n --arg username "$API_USERNAME" --arg password "$API_PASSWORD" '{username: $username, password: $password}')
LOGIN_RESPONSE=$(curl -sS -X POST "$API_URL/auth/login" \
  -H "Content-Type: application/json" \
  -d "$LOGIN_BODY")

TOKEN=$(printf '%s' "$LOGIN_RESPONSE" | jq -er '.access_token')
AUTH_HEADER="Authorization: Bearer $TOKEN"

echo "=== Gym Tracker API — Quick Test ==="
echo

echo "1. Health check..."
curl -fsS "$API_URL/health" | jq .
echo

echo "2. Текущий пользователь..."
CURRENT_USER=$(curl -fsS -H "$AUTH_HEADER" "$API_URL/users/me")
echo "$CURRENT_USER" | jq .
ATHLETE_ID=$(printf '%s' "$CURRENT_USER" | jq -er '.id')
USER_ROLE=$(printf '%s' "$CURRENT_USER" | jq -r '.role')
if [ "$USER_ROLE" != "athlete" ]; then
  echo "Ошибка: ожидалась роль athlete, получена: $USER_ROLE" >&2
  exit 1
fi
echo

echo "3. Создаём новую тренировочную сессию..."
SESSION_BODY=$(jq -n --argjson athlete_id "$ATHLETE_ID" --arg notes "Тестовая тренировка — грудь" '{athlete_id: $athlete_id, notes: $notes}')
SESSION=$(curl -fsS -X POST "$API_URL/sessions" \
  -H "$AUTH_HEADER" \
  -H "Content-Type: application/json" \
  -d "$SESSION_BODY")
SESSION_ID=$(printf '%s' "$SESSION" | jq -er '.id')
echo "Создана сессия #$SESSION_ID"
printf '%s' "$SESSION" | jq .
echo

echo "4. Добавляем подходы (Жим лёжа 80 кг)..."
for REPS in 8 8 7 6; do
  SET_BODY=$(jq -n --arg exercise_name "Жим лёжа" --argjson weight_kg 80 --argjson reps "$REPS" '{exercise_name: $exercise_name, weight_kg: $weight_kg, reps: $reps}')
  curl -fsS -X POST "$API_URL/sessions/$SESSION_ID/sets" \
    -H "$AUTH_HEADER" \
    -H "Content-Type: application/json" \
    -d "$SET_BODY" \
    | jq -c '{set_number, weight_kg, reps}'
done
echo

echo "5. Добавляем подходы (Жим гантелей лёжа 30 кг)..."
for REPS in 10 9 8; do
  SET_BODY=$(jq -n --arg exercise_name "Жим гантелей лёжа" --argjson weight_kg 30 --argjson reps "$REPS" '{exercise_name: $exercise_name, weight_kg: $weight_kg, reps: $reps}')
  curl -fsS -X POST "$API_URL/sessions/$SESSION_ID/sets" \
    -H "$AUTH_HEADER" \
    -H "Content-Type: application/json" \
    -d "$SET_BODY" \
    | jq -c '{set_number, weight_kg, reps}'
done
echo

echo "6. Все подходы сессии #$SESSION_ID:"
curl -fsS -H "$AUTH_HEADER" "$API_URL/sessions/$SESSION_ID/sets" | jq -c '.[] | {exercise_name, set_number, weight_kg, reps}'
echo

echo "7. Рекомендация по прогрессии (Жим лёжа)..."
curl -fsS -X POST "$API_URL/progression/%D0%96%D0%B8%D0%BC%20%D0%BB%D1%91%D0%B6%D0%B0" \
  -H "$AUTH_HEADER" \
  -H "Content-Type: application/json" \
  -d '{
  "reps_list": [8, 8, 7, 6],
  "weight_kg": 80.0,
  "target_reps_min": 6,
  "target_reps_max": 10
}' | jq .
echo

echo "8. Завершаем сессию #$SESSION_ID..."
curl -fsS -X POST "$API_URL/sessions/$SESSION_ID/complete" -H "$AUTH_HEADER" | jq .
echo

echo "9. Последние метрики (athlete_id=$ATHLETE_ID, limit=5):"
curl -fsS -H "$AUTH_HEADER" "$API_URL/metrics?athlete_id=$ATHLETE_ID&limit=5" \
  | jq -c '.[] | {workout_date, exercise_name, weight_kg, reps, tonnage, est_1rm}'
echo

echo "=== Тест завершён! ==="
