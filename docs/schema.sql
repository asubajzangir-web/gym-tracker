-- Gym Tracker Database Schema
-- Идемпотентная схема с поддержкой trainer/athlete/admin ролей

DROP TABLE IF EXISTS audit_log CASCADE;
DROP TABLE IF EXISTS workout_sets CASCADE;
DROP TABLE IF EXISTS workouts CASCADE;
DROP TABLE IF EXISTS training_targets CASCADE;
DROP TABLE IF EXISTS training_cycles CASCADE;
DROP TABLE IF EXISTS exercises CASCADE;
DROP TABLE IF EXISTS muscle_groups CASCADE;
DROP TABLE IF EXISTS trainer_athletes CASCADE;
DROP TABLE IF EXISTS users CASCADE;
DROP VIEW IF EXISTS v_set_metrics CASCADE;

-- Пользователи: атлеты, тренеры, администраторы
CREATE TABLE users (
    id            integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    username      text NOT NULL UNIQUE,
    full_name     text NOT NULL,
    role          text NOT NULL CHECK (role IN ('athlete', 'trainer', 'admin')),
    password_hash text,
    created_at    timestamptz NOT NULL DEFAULT now()
);

-- Связь тренер ↔ атлет
CREATE TABLE trainer_athletes (
    trainer_id  integer NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    athlete_id  integer NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    assigned_at date NOT NULL DEFAULT CURRENT_DATE,
    PRIMARY KEY (trainer_id, athlete_id),
    CHECK (trainer_id <> athlete_id)
);

-- Группы мышц
CREATE TABLE muscle_groups (
    id    integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name  text NOT NULL UNIQUE
);

-- Упражнения
CREATE TABLE exercises (
    id               integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name             text NOT NULL UNIQUE,
    muscle_group_id  integer NOT NULL REFERENCES muscle_groups (id),
    exercise_type    text NOT NULL DEFAULT 'compound'
        CHECK (exercise_type IN ('compound', 'isolation'))
);

-- Тренировочные циклы (программы от тренера)
CREATE TABLE training_cycles (
    id          integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    athlete_id  integer NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    trainer_id  integer NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    title       text NOT NULL,
    starts_on   date NOT NULL,
    ends_on     date NOT NULL,
    notes       text,
    CHECK (ends_on >= starts_on)
);

-- Целевые показатели по упражнениям в рамках цикла
CREATE TABLE training_targets (
    id             integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    cycle_id       integer NOT NULL REFERENCES training_cycles (id) ON DELETE CASCADE,
    exercise_id    integer NOT NULL REFERENCES exercises (id),
    target_weight  numeric(6, 2) NOT NULL CHECK (target_weight >= 0),
    target_reps    integer NOT NULL CHECK (target_reps > 0),
    target_sets    integer NOT NULL CHECK (target_sets > 0),
    recommendation text,
    UNIQUE (cycle_id, exercise_id)
);

-- Тренировочные сессии (одна тренировка = один workout)
CREATE TABLE workouts (
    id            integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    athlete_id    integer NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    cycle_id      integer REFERENCES training_cycles (id) ON DELETE SET NULL,
    workout_date  timestamptz NOT NULL DEFAULT now(),
    notes         text,
    status        text NOT NULL DEFAULT 'in_progress'
        CHECK (status IN ('in_progress', 'completed', 'cancelled'))
);
CREATE INDEX idx_workouts_athlete_date ON workouts (athlete_id, workout_date DESC);

-- Подходы в рамках тренировки
CREATE TABLE workout_sets (
    id           integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    workout_id   integer NOT NULL REFERENCES workouts (id) ON DELETE CASCADE,
    exercise_id  integer NOT NULL REFERENCES exercises (id),
    set_number   integer NOT NULL CHECK (set_number > 0),
    weight_kg    numeric(6, 2) NOT NULL CHECK (weight_kg >= 0),
    reps         integer NOT NULL CHECK (reps > 0),
    rpe          numeric(3, 1) CHECK (rpe IS NULL OR (rpe >= 1 AND rpe <= 10))
);
CREATE INDEX idx_workout_sets_workout ON workout_sets (workout_id);
CREATE INDEX idx_workout_sets_exercise ON workout_sets (exercise_id);

-- Аудит действий
CREATE TABLE audit_log (
    id          integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    actor_id    integer REFERENCES users (id),
    table_name  text NOT NULL,
    record_id   integer NOT NULL,
    action      text NOT NULL CHECK (action IN ('insert', 'update', 'delete')),
    old_data    jsonb,
    new_data    jsonb,
    created_at  timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX idx_audit_log_created ON audit_log (created_at DESC);

-- View: метрики по подходам с расчётом тоннажа и 1RM
-- prev_weight_kg — вес последнего подхода ПРЕДЫДУЩЕЙ завершённой тренировки того же упражнения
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
