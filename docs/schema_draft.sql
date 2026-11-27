-- Черновик схемы PostgreSQL для Gym Tracker.
-- Сегодня приложение его не выполняет: консольный прототип работает в памяти.
-- Подключение и миграции — этап 2, до 7 декабря.
--
-- Нормальная форма: название группы мышц лежит только в muscle_groups,
-- название упражнения — только в exercises, роль человека — только в users.
-- Факт (workout_sets) отделён от плана тренера (training_targets).

CREATE TABLE users (
    id            integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    username      text NOT NULL UNIQUE,
    full_name     text NOT NULL,
    role          text NOT NULL CHECK (role IN ('athlete', 'coach', 'admin')),
    created_at    timestamptz NOT NULL DEFAULT now()
);

-- Кто кого ведёт. Тренер и подопечный — оба строки в users, поэтому две ссылки.
-- Один подопечный закреплён за одним тренером, у тренера подопечных много.
CREATE TABLE coach_athletes (
    coach_id    integer NOT NULL REFERENCES users (id),
    athlete_id  integer NOT NULL REFERENCES users (id),
    assigned_at date NOT NULL DEFAULT CURRENT_DATE,
    PRIMARY KEY (coach_id, athlete_id),
    CHECK (coach_id <> athlete_id)
);

CREATE TABLE muscle_groups (
    id    integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name  text NOT NULL UNIQUE
);

CREATE TABLE exercises (
    id               integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name             text NOT NULL UNIQUE,
    muscle_group_id  integer NOT NULL REFERENCES muscle_groups (id),
    exercise_type    text NOT NULL DEFAULT 'compound'
        CHECK (exercise_type IN ('compound', 'isolation'))
);

-- Цикл, который тренер назначает подопечному: даты и общая пометка.
CREATE TABLE training_cycles (
    id          integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    athlete_id  integer NOT NULL REFERENCES users (id),
    coach_id    integer NOT NULL REFERENCES users (id),
    title       text NOT NULL,
    starts_on   date NOT NULL,
    ends_on     date NOT NULL,
    notes       text,
    CHECK (ends_on >= starts_on)
);

-- План на упражнение внутри цикла: целевой вес, повторения и рекомендация тренера.
-- Это не выполненный подход, а задание. Выполненное пишется в workout_sets.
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

CREATE TABLE workouts (
    id            integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    athlete_id    integer NOT NULL REFERENCES users (id),
    cycle_id      integer REFERENCES training_cycles (id) ON DELETE SET NULL,
    workout_date  date NOT NULL DEFAULT CURRENT_DATE,
    notes         text
);

CREATE TABLE workout_sets (
    id           integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    workout_id   integer NOT NULL REFERENCES workouts (id) ON DELETE CASCADE,
    exercise_id  integer NOT NULL REFERENCES exercises (id),
    set_number   integer NOT NULL CHECK (set_number > 0),
    weight_kg    numeric(6, 2) NOT NULL CHECK (weight_kg >= 0),
    reps         integer NOT NULL CHECK (reps > 0),
    rpe          numeric(3, 1) CHECK (rpe IS NULL OR (rpe >= 1 AND rpe <= 10))
);

-- Кто, что и когда поменял. old_data/new_data — снимок строки, без паролей:
-- паролей в схеме нет.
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
