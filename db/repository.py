

from dataclasses import dataclass
from datetime import datetime
from typing import Optional
from db.connection import DatabaseConnection

MUSCLE_KEYWORDS = {
    "Ноги": ("присед", "ног", "румын", "икр", "выпад", "squat", "leg"),
    "Грудь": ("жим", "брусь", "груд", "bench", "dips"),
    "Спина": ("тяг", "подтяг", "спин", "deadlift", "pull"),
    "Плечи": ("армейс", "мах", "плеч", "ohp"),
    "Руки": ("бицепс", "трицепс", "молот", "француз", "рук"),
}

@dataclass
class User:
    id: int
    username: str
    full_name: str
    role: str

@dataclass
class TrainingSession:
    id: int
    athlete_id: int
    workout_date: datetime
    status: str
    notes: Optional[str] = None
    cycle_id: Optional[int] = None

@dataclass
class WorkoutSet:
    id: int
    workout_id: int
    exercise_id: int
    exercise_name: str
    set_number: int
    weight_kg: float
    reps: int
    rpe: Optional[float] = None

@dataclass
class ExerciseHistory:
    exercise_id: int
    exercise_name: str
    workout_date: datetime
    weight_kg: float
    reps: int
    tonnage: float
    est_1rm: float

# ==================== ПОЛЬЗОВАТЕЛИ ====================

def create_user(username: str, full_name: str, role: str, password_hash: str) -> User:

    if role not in ('athlete', 'trainer', 'admin'):
        raise ValueError(f"Недопустимая роль: {role}")

    with DatabaseConnection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO users (username, full_name, role, password_hash)
                VALUES (%s, %s, %s, %s)
                RETURNING id, username, full_name, role;
                """,
                (username, full_name, role, password_hash),
            )
            row = cur.fetchone()
            return User(**row)

def get_user_credentials(username: str) -> Optional[dict]:
    with DatabaseConnection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, username, password_hash FROM users WHERE LOWER(username) = LOWER(%s);",
                (username,),
            )
            row = cur.fetchone()
            return dict(row) if row else None

def set_user_password(username: str, password_hash: str) -> None:
    with DatabaseConnection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE users SET password_hash = %s WHERE LOWER(username) = LOWER(%s);",
                (password_hash, username),
            )
            if cur.rowcount == 0:
                raise ValueError(f"Пользователь {username!r} не найден")

def get_user_by_id(user_id: int) -> Optional[User]:
    with DatabaseConnection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, username, full_name, role FROM users WHERE id = %s;",
                (user_id,),
            )
            row = cur.fetchone()
            return User(**row) if row else None

def get_user_by_username(username: str) -> Optional[User]:
    with DatabaseConnection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, username, full_name, role FROM users WHERE LOWER(username) = LOWER(%s);",
                (username,),
            )
            row = cur.fetchone()
            return User(**row) if row else None

def list_users(role: Optional[str] = None, limit: int = 100) -> list[User]:
    with DatabaseConnection() as conn:
        with conn.cursor() as cur:
            if role:
                cur.execute(
                    "SELECT id, username, full_name, role FROM users WHERE role = %s ORDER BY id LIMIT %s;",
                    (role, limit),
                )
            else:
                cur.execute(
                    "SELECT id, username, full_name, role FROM users ORDER BY id LIMIT %s;",
                    (limit,),
                )
            return [User(**row) for row in cur.fetchall()]

# ==================== СВЯЗИ ТРЕНЕР ↔ АТЛЕТ ====================

def assign_trainer_to_athlete(trainer_id: int, athlete_id: int) -> None:

    if trainer_id == athlete_id:
        raise ValueError("Тренер и атлет должны быть разными людьми")

    trainer = get_user_by_id(trainer_id)
    athlete = get_user_by_id(athlete_id)

    if not trainer or trainer.role != 'trainer':
        raise ValueError(f"Пользователь {trainer_id} не является тренером")
    if not athlete or athlete.role != 'athlete':
        raise ValueError(f"Пользователь {athlete_id} не является атлетом")

    with DatabaseConnection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO trainer_athletes (trainer_id, athlete_id)
                VALUES (%s, %s)
                ON CONFLICT (trainer_id, athlete_id) DO NOTHING;
                """,
                (trainer_id, athlete_id),
            )

def get_athletes_by_trainer(trainer_id: int) -> list[User]:

    with DatabaseConnection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT u.id, u.username, u.full_name, u.role
                FROM users u
                JOIN trainer_athletes ta ON ta.athlete_id = u.id
                WHERE ta.trainer_id = %s
                ORDER BY u.username;
                """,
                (trainer_id,),
            )
            return [User(**row) for row in cur.fetchall()]

def is_trainer_of(trainer_id: int, athlete_id: int) -> bool:

    with DatabaseConnection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT 1 FROM trainer_athletes WHERE trainer_id = %s AND athlete_id = %s;",
                (trainer_id, athlete_id),
            )
            return cur.fetchone() is not None

# ==================== УПРАЖНЕНИЯ ====================

def _resolve_muscle_group_id(cur, exercise_name: str) -> int:

    lower_name = exercise_name.lower()

    for group_name, keywords in MUSCLE_KEYWORDS.items():
        if any(word in lower_name for word in keywords):
            cur.execute(
                "SELECT id FROM muscle_groups WHERE LOWER(name) = LOWER(%s) LIMIT 1;",
                (group_name,),
            )
            row = cur.fetchone()
            if row:
                return row["id"]

    # Дефолтная группа "Общее"
    cur.execute("SELECT id FROM muscle_groups WHERE name = 'Общее' LIMIT 1;")
    row = cur.fetchone()
    if row:
        return row["id"]

    # Если ничего нет — создать
    cur.execute("INSERT INTO muscle_groups (name) VALUES ('Общее') RETURNING id;")
    return cur.fetchone()["id"]

def get_or_create_exercise_id(cur, name: str, exercise_type: str = "compound") -> int:

    cur.execute(
        "SELECT id FROM exercises WHERE LOWER(name) = LOWER(%s);",
        (name,),
    )
    row = cur.fetchone()
    if row:
        return row["id"]

    muscle_group_id = _resolve_muscle_group_id(cur, name)
    cur.execute(
        """
        INSERT INTO exercises (name, muscle_group_id, exercise_type)
        VALUES (%s, %s, %s)
        RETURNING id;
        """,
        (name, muscle_group_id, exercise_type),
    )
    return cur.fetchone()["id"]

# ==================== ТРЕНИРОВОЧНЫЕ СЕССИИ ====================

def create_training_session(
    athlete_id: int,
    notes: Optional[str] = None,
    status: str = "in_progress",
    cycle_id: Optional[int] = None,
) -> TrainingSession:

    with DatabaseConnection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO workouts (athlete_id, notes, status, cycle_id)
                VALUES (%s, %s, %s, %s)
                RETURNING id, athlete_id, workout_date, status, notes, cycle_id;
                """,
                (athlete_id, notes, status, cycle_id),
            )
            row = cur.fetchone()
            return TrainingSession(**row)

def get_training_session(session_id: int, athlete_id: Optional[int] = None) -> Optional[TrainingSession]:

    with DatabaseConnection() as conn:
        with conn.cursor() as cur:
            if athlete_id is not None:
                cur.execute(
                    """
                    SELECT id, athlete_id, workout_date, status, notes, cycle_id
                    FROM workouts
                    WHERE id = %s AND athlete_id = %s;
                    """,
                    (session_id, athlete_id),
                )
            else:
                cur.execute(
                    """
                    SELECT id, athlete_id, workout_date, status, notes, cycle_id
                    FROM workouts
                    WHERE id = %s;
                    """,
                    (session_id,),
                )
            row = cur.fetchone()
            return TrainingSession(**row) if row else None

def list_training_sessions(
    athlete_id: int,
    limit: int = 20,
    status: Optional[str] = None,
) -> list[TrainingSession]:
    with DatabaseConnection() as conn:
        with conn.cursor() as cur:
            if status:
                cur.execute(
                    """
                    SELECT id, athlete_id, workout_date, status, notes, cycle_id
                    FROM workouts
                    WHERE athlete_id = %s AND status = %s
                    ORDER BY workout_date DESC
                    LIMIT %s;
                    """,
                    (athlete_id, status, limit),
                )
            else:
                cur.execute(
                    """
                    SELECT id, athlete_id, workout_date, status, notes, cycle_id
                    FROM workouts
                    WHERE athlete_id = %s
                    ORDER BY workout_date DESC
                    LIMIT %s;
                    """,
                    (athlete_id, limit),
                )
            return [TrainingSession(**row) for row in cur.fetchall()]

def complete_training_session(session_id: int, athlete_id: int) -> None:
    with DatabaseConnection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE workouts
                SET status = 'completed'
                WHERE id = %s AND athlete_id = %s AND status = 'in_progress';
                """,
                (session_id, athlete_id),
            )
            if cur.rowcount == 0:
                raise ValueError(f"Сессия {session_id} не найдена или уже завершена")


# ==================== ТРЕНИРОВОЧНЫЕ ЦИКЛИ ====================

def create_training_cycle(
    athlete_id: int,
    trainer_id: int,
    title: str,
    starts_on: str,
    ends_on: str,
    notes: Optional[str] = None,
) -> dict:

    with DatabaseConnection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO training_cycles (athlete_id, trainer_id, title, starts_on, ends_on, notes)
                VALUES (%s, %s, %s, %s, %s, %s)
                RETURNING id, athlete_id, trainer_id, title, starts_on, ends_on, notes;
                """,
                (athlete_id, trainer_id, title, starts_on, ends_on, notes),
            )
            row = cur.fetchone()
            return dict(row)

def get_training_cycle(cycle_id: int, athlete_id: Optional[int] = None) -> Optional[dict]:

    with DatabaseConnection() as conn:
        with conn.cursor() as cur:
            if athlete_id is not None:
                cur.execute(
                    """
                    SELECT id, athlete_id, trainer_id, title, starts_on, ends_on, notes
                    FROM training_cycles
                    WHERE id = %s AND athlete_id = %s;
                    """,
                    (cycle_id, athlete_id),
                )
            else:
                cur.execute(
                    """
                    SELECT id, athlete_id, trainer_id, title, starts_on, ends_on, notes
                    FROM training_cycles
                    WHERE id = %s;
                    """,
                    (cycle_id,),
                )
            row = cur.fetchone()
            return dict(row) if row else None

def list_training_cycles_by_athlete(
    athlete_id: int,
    limit: int = 20,
) -> list[dict]:

    with DatabaseConnection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, athlete_id, trainer_id, title, starts_on, ends_on, notes
                FROM training_cycles
                WHERE athlete_id = %s
                ORDER BY starts_on DESC
                LIMIT %s;
                """,
                (athlete_id, limit),
            )
            return [dict(row) for row in cur.fetchall()]

def list_training_cycles_by_trainer(
    trainer_id: int,
    limit: int = 20,
) -> list[dict]:

    with DatabaseConnection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT tc.id, tc.athlete_id, tc.trainer_id, tc.title, tc.starts_on, tc.ends_on, tc.notes
                FROM training_cycles tc
                WHERE tc.trainer_id = %s
                ORDER BY tc.starts_on DESC
                LIMIT %s;
                """,
                (trainer_id, limit),
            )
            return [dict(row) for row in cur.fetchall()]

# ==================== ЦЕЛИ ТРЕНИРОВА ====================

def create_training_target(
    cycle_id: int,
    exercise_id: int,
    target_weight: float,
    target_reps: int,
    target_sets: int,
    recommendation: Optional[str] = None,
) -> dict:

    with DatabaseConnection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO training_targets (cycle_id, exercise_id, target_weight, target_reps, target_sets, recommendation)
                VALUES (%s, %s, %s, %s, %s, %s)
                RETURNING id, cycle_id, exercise_id, target_weight, target_reps, target_sets, recommendation;
                """,
                (cycle_id, exercise_id, target_weight, target_reps, target_sets, recommendation),
            )
            row = cur.fetchone()
            return dict(row)

def get_training_target(
    target_id: int,
) -> Optional[dict]:

    with DatabaseConnection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, cycle_id, exercise_id, target_weight, target_reps, target_sets, recommendation
                FROM training_targets
                WHERE id = %s;
                """,
                (target_id,),
            )
            row = cur.fetchone()
            return dict(row) if row else None

def list_training_targets_by_cycle(
    cycle_id: int,
) -> list[dict]:

    with DatabaseConnection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, cycle_id, exercise_id, target_weight, target_reps, target_sets, recommendation
                FROM training_targets
                WHERE cycle_id = %s;
                """,
                (cycle_id,),
            )
            return [dict(row) for row in cur.fetchall()]

def get_cycle_plan_vs_fact(cycle_id: int) -> list[dict]:
    with DatabaseConnection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    tt.cycle_id,
                    tt.exercise_id,
                    e.name AS exercise_name,
                    tt.target_weight,
                    tt.target_reps AS target_reps,
                    tt.target_sets AS target_sets,
                    COUNT(DISTINCT ws.workout_id) AS fact_workouts,
                    COUNT(ws.id) AS fact_total_sets,
                    MAX(ws.weight_kg) AS fact_max_weight,
                    MAX(ws.reps) AS fact_max_reps,
                    MAX(ws.weight_kg * (1 + ws.reps / 30.0)) AS fact_best_est_1rm,
                    ROUND(AVG(ws.weight_kg), 2) AS fact_avg_weight
                FROM training_targets tt
                JOIN training_cycles tc ON tc.id = tt.cycle_id
                JOIN exercises e ON e.id = tt.exercise_id
                LEFT JOIN workouts w
                    ON w.athlete_id = tc.athlete_id
                   AND w.status = 'completed'
                   AND w.cycle_id = tt.cycle_id
                LEFT JOIN workout_sets ws
                    ON ws.workout_id = w.id
                   AND ws.exercise_id = tt.exercise_id
                WHERE tt.cycle_id = %s
                GROUP BY tt.cycle_id, tt.exercise_id, e.name, tt.target_weight, tt.target_reps, tt.target_sets
                ORDER BY e.name;
                """,
                (cycle_id,),
            )
            return [dict(row) for row in cur.fetchall()]

def update_training_target(
    target_id: int,
    target_weight: Optional[float] = None,
    target_reps: Optional[int] = None,
    target_sets: Optional[int] = None,
    recommendation: Optional[str] = None,
) -> dict:

    with DatabaseConnection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE training_targets
                SET target_weight = COALESCE(%s, target_weight),
                    target_reps = COALESCE(%s, target_reps),
                    target_sets = COALESCE(%s, target_sets),
                    recommendation = COALESCE(%s, recommendation)
                WHERE id = %s
                RETURNING id, cycle_id, exercise_id, target_weight, target_reps, target_sets, recommendation;
                """,
                (target_weight, target_reps, target_sets, recommendation, target_id),
            )
            row = cur.fetchone()
            return dict(row) if row else None

def delete_training_target(
    target_id: int,
) -> bool:

    with DatabaseConnection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "DELETE FROM training_targets WHERE id = %s;",
                (target_id,),
            )
            return cur.rowcount > 0

# ==================== ПОДХОДЫ ====================

def add_set_to_session(
    session_id: int,
    exercise_name: str,
    weight_kg: float,
    reps: int,
    rpe: Optional[float] = None,
) -> WorkoutSet:

    with DatabaseConnection() as conn:
        with conn.cursor() as cur:
            # Получить или создать упражнение
            exercise_id = get_or_create_exercise_id(cur, exercise_name)

            # Вычислить номер подхода
            cur.execute(
                "SELECT COALESCE(MAX(set_number), 0) FROM workout_sets WHERE workout_id = %s AND exercise_id = %s;",
                (session_id, exercise_id),
            )
            max_set = cur.fetchone()["coalesce"]
            set_number = max_set + 1

            # Вставить подход
            cur.execute(
                """
                INSERT INTO workout_sets (workout_id, exercise_id, set_number, weight_kg, reps, rpe)
                VALUES (%s, %s, %s, %s, %s, %s)
                RETURNING id, workout_id, exercise_id, set_number, weight_kg, reps, rpe;
                """,
                (session_id, exercise_id, set_number, weight_kg, reps, rpe),
            )
            row = dict(cur.fetchone())
            row["exercise_name"] = exercise_name
            return WorkoutSet(**row)

def get_session_sets(session_id: int) -> list[WorkoutSet]:

    with DatabaseConnection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT ws.id, ws.workout_id, ws.exercise_id, e.name as exercise_name,
                       ws.set_number, ws.weight_kg, ws.reps, ws.rpe
                FROM workout_sets ws
                JOIN exercises e ON e.id = ws.exercise_id
                WHERE ws.workout_id = %s
                ORDER BY ws.id;
                """,
                (session_id,),
            )
            return [WorkoutSet(**row) for row in cur.fetchall()]

# ==================== ИСТОРИЯ И МЕТРИКИ ====================

def get_exercise_history(
    athlete_id: int,
    exercise_name: str,
    limit: int = 20,
) -> list[ExerciseHistory]:

    with DatabaseConnection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    e.id as exercise_id,
                    e.name as exercise_name,
                    w.workout_date,
                    ws.weight_kg,
                    ws.reps,
                    ROUND(ws.weight_kg * ws.reps, 2) as tonnage,
                    ROUND(ws.weight_kg * (1 + ws.reps / 30.0), 2) as est_1rm
                FROM workout_sets ws
                JOIN workouts w ON w.id = ws.workout_id
                JOIN exercises e ON e.id = ws.exercise_id
                WHERE w.athlete_id = %s
                  AND LOWER(e.name) = LOWER(%s)
                  AND w.status = 'completed'
                ORDER BY w.workout_date DESC, ws.set_number
                LIMIT %s;
                """,
                (athlete_id, exercise_name, limit),
            )
            return [ExerciseHistory(**row) for row in cur.fetchall()]

def get_recent_metrics(athlete_id: int, limit: int = 10) -> list[dict]:

    with DatabaseConnection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, workout_id, athlete_id, workout_date, exercise_id, exercise_name,
                       set_number, weight_kg, reps, rpe, tonnage, est_1rm, prev_weight_kg
                FROM v_set_metrics
                WHERE athlete_id = %s
                ORDER BY workout_date DESC, id DESC
                LIMIT %s;
                """,
                (athlete_id, limit),
            )
            return [dict(row) for row in cur.fetchall()]


# ==================== CLI COMPATIBILITY ====================

def save_parsed_workout(
    exercise_name: str,
    weight_kg: float,
    reps_list: list[int],
    athlete_id: int,
    notes: Optional[str] = None,
) -> dict:
    """Сохранить parsed workout: создать сессию, добавить подходы и завершить сессию."""
    session = create_training_session(athlete_id=athlete_id, notes=notes)
    for reps in reps_list:
        add_set_to_session(
            session_id=session.id,
            exercise_name=exercise_name,
            weight_kg=weight_kg,
            reps=reps,
            rpe=None,
        )
    complete_training_session(session.id, athlete_id)
    return {"workout_id": session.id}
