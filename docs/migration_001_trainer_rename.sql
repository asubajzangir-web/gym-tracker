-- Migration 001: Rename coach → trainer, add session status, indexes
-- Безопасно применяется к существующей базе с данными

BEGIN;

-- 1. Удалить view, которые зависят от workouts
DROP VIEW IF EXISTS v_set_metrics CASCADE;

-- 2. Обновить проверку роли в users
ALTER TABLE users DROP CONSTRAINT IF EXISTS users_role_check;
ALTER TABLE users ADD CONSTRAINT users_role_check
    CHECK (role IN ('athlete', 'trainer', 'admin', 'coach'));

-- 3. Обновить существующих тренеров (coach → trainer)
UPDATE users SET role = 'trainer' WHERE role = 'coach';

-- 4. Ужесточить проверку (только trainer, без coach)
ALTER TABLE users DROP CONSTRAINT users_role_check;
ALTER TABLE users ADD CONSTRAINT users_role_check
    CHECK (role IN ('athlete', 'trainer', 'admin'));

-- 5. Переименовать coach_athletes → trainer_athletes
ALTER TABLE coach_athletes RENAME TO trainer_athletes;
ALTER TABLE trainer_athletes RENAME COLUMN coach_id TO trainer_id;

-- 6. Переименовать колонку coach_id → trainer_id в training_cycles
ALTER TABLE training_cycles RENAME COLUMN coach_id TO trainer_id;

-- 7. Добавить статус сессии в workouts
ALTER TABLE workouts ADD COLUMN IF NOT EXISTS status text DEFAULT 'completed'
    CHECK (status IN ('in_progress', 'completed', 'cancelled'));

-- 8. Изменить workout_date на timestamptz (сохранить существующие даты)
-- Сначала добавляем новую колонку
ALTER TABLE workouts ADD COLUMN workout_date_new timestamptz;
-- Копируем данные
UPDATE workouts SET workout_date_new = workout_date::date::timestamptz;
-- Удаляем старую колонку
ALTER TABLE workouts DROP COLUMN workout_date;
-- Переименовываем новую
ALTER TABLE workouts RENAME COLUMN workout_date_new TO workout_date;
-- Устанавливаем дефолт
ALTER TABLE workouts ALTER COLUMN workout_date SET DEFAULT now();
-- Делаем NOT NULL
ALTER TABLE workouts ALTER COLUMN workout_date SET NOT NULL;

-- 9. Добавить индексы
CREATE INDEX IF NOT EXISTS idx_workouts_athlete_date ON workouts (athlete_id, workout_date DESC);
CREATE INDEX IF NOT EXISTS idx_workout_sets_workout ON workout_sets (workout_id);
CREATE INDEX IF NOT EXISTS idx_workout_sets_exercise ON workout_sets (exercise_id);
CREATE INDEX IF NOT EXISTS idx_audit_log_created ON audit_log (created_at DESC);

-- 10. Пересоздать view с новыми полями
CREATE OR REPLACE VIEW v_set_metrics AS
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
    LAG(s.weight_kg) OVER (
        PARTITION BY w.athlete_id, s.exercise_id
        ORDER BY w.workout_date, w.id, s.set_number
    ) AS prev_weight_kg
FROM workout_sets s
JOIN workouts w ON w.id = s.workout_id
JOIN exercises e ON e.id = s.exercise_id;

COMMIT;
