"""
Переработанный слой репозитория с фокусом на изоляцию данных по athlete_id
и поддержку тренировочных сессий как полноценной сущности.
"""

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
    """История выполнения упражнения конкретным атлетом"""
    exercise_id: int
    exercise_name: str
    workout_date: datetime
    weight_kg: float
    reps: int
    tonnage: float
    est_1rm: float


# ==================== ПОЛЬЗОВАТЕЛИ ====================

def create_user(username: str, full_name: str, role: str) -> User:
    """Регистрация нового пользователя"""
    if role not in ('athlete', 'trainer', 'admin'):
        raise ValueError(f"Недопустимая роль: {role}")

    with DatabaseConnection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO users (username, full_name, role)
                VALUES (%s, %s, %s)
                RETURNING id, username, full_name, role;
                """,
                (username, full_name, role),
            )
            row = cur.fetchone()
            return User(**row)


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
    """Список пользователей с фильтром по роли (для админа)"""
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
    """Назначить атлета тренеру"""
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
    """Список атлетов конкретного тренера"""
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
    """Проверка: является ли trainer_id тренером athlete_id"""
    with DatabaseConnection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT 1 FROM trainer_athletes WHERE trainer_id = %s AND athlete_id = %s;",
                (trainer_id, athlete_id),
            )
            return cur.fetchone() is not None


# ==================== УПРАЖНЕНИЯ ====================

def _resolve_muscle_group_id(cur, exercise_name: str) -> int:
    """Определить группу мышц по названию упражнения"""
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
    """Найти или создать упражнение по названию"""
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
) -> TrainingSession:
    """Создать новую тренировочную сессию"""
    with DatabaseConnection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO workouts (athlete_id, notes, status)
                VALUES (%s, %s, %s)
                RETURNING id, athlete_id, workout_date, status, notes, cycle_id;
                """,
                (athlete_id, notes, status),
            )
            row = cur.fetchone()
            return TrainingSession(**row)


def get_training_session(session_id: int, athlete_id: Optional[int] = None) -> Optional[TrainingSession]:
    """Получить тренировочную сессию (с проверкой прав по athlete_id)"""
    with DatabaseConnection() as conn:
        with conn.cursor() as cur:
            if athlete_id:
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
    """Список тренировочных сессий конкретного атлета"""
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
    """Завершить сессию (изменить статус на completed)"""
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


# ==================== ПОДХОДЫ ====================

def add_set_to_session(
    session_id: int,
    exercise_name: str,
    weight_kg: float,
    reps: int,
    rpe: Optional[float] = None,
) -> WorkoutSet:
    """Добавить подход к тренировочной сессии"""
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
    """Все подходы конкретной тренировочной сессии"""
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
    """История выполнения упражнения конкретным атлетом (для расчёта прогрессии)"""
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
    """Последние метрики конкретного атлета"""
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
