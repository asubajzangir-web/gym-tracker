-- Migration 002: Fix prev_weight_kg in v_set_metrics
-- Должен быть вес последнего подхода ПРЕДЫДУЩЕЙ завершённой тренировки
-- Безопасно для существующей базы: только пересоздаёт view

BEGIN;

DROP VIEW IF EXISTS v_set_metrics CASCADE;

CREATE OR REPLACE VIEW v_set_metrics AS
WITH workout_exercise_last_set AS (
    SELECT
        w.id AS workout_id,
        w.athlete_id,
        w.workout_date,
        e.id AS exercise_id,
        e.name AS exercise_name,
        s.set_number AS last_set_number,
        s.weight_kg AS last_weight_kg
    FROM workout_sets s
    JOIN workouts w ON w.id = s.workout_id
    JOIN exercises e ON e.id = s.exercise_id
    WHERE w.status = 'completed'
      AND s.set_number = (
          SELECT MAX(set_number)
          FROM workout_sets ws2
          WHERE ws2.workout_id = w.id AND ws2.exercise_id = e.id
      )
),
workout_exercise_with_prev AS (
    SELECT
        workout_id,
        athlete_id,
        workout_date,
        exercise_id,
        exercise_name,
        LAG(last_weight_kg) OVER (
            PARTITION BY athlete_id, exercise_id
            ORDER BY workout_date, workout_id
        ) AS prev_weight_kg
    FROM workout_exercise_last_set
)
SELECT
    s.id,
    w.id AS workout_id,
    w.athlete_id,
    w.workout_date,
    e.id AS exercise_id,
    e.name AS exercise_name,
    s.set_number,
    s.weight_kg,
    s.reps,
    s.rpe,
    ROUND(s.weight_kg * s.reps, 2) AS tonnage,
    ROUND(s.weight_kg * (1 + s.reps / 30.0), 2) AS est_1rm,
    wewp.prev_weight_kg
FROM workout_sets s
JOIN workouts w ON w.id = s.workout_id
JOIN exercises e ON e.id = s.exercise_id
LEFT JOIN workout_exercise_with_prev wewp
    ON wewp.workout_id = w.id
   AND wewp.exercise_id = e.id;

COMMIT;
