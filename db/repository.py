from db.connection import DatabaseConnection


def _resolve_muscle_group_id(cur, exercise_name: str) -> int:
    lower_name = exercise_name.lower()
    preferred_group = None

    if any(k in lower_name for k in ("присед", "ног", "румын", "икр", "выпад", "squat", "leg")):
        preferred_group = "Ноги"
    elif any(k in lower_name for k in ("жим", "брусь", "груд", "bench", "dips")):
        preferred_group = "Грудь"
    elif any(k in lower_name for k in ("тяг", "подтяг", "спин", "deadlift", "pull")):
        preferred_group = "Спина"
    elif any(k in lower_name for k in ("армейс", "мах", "плеч", "ohp")):
        preferred_group = "Плечи"
    elif any(k in lower_name for k in ("бицепс", "трицепс", "молот", "француз", "рук")):
        preferred_group = "Руки"

    if preferred_group:
        cur.execute(
            "SELECT id FROM muscle_groups WHERE LOWER(name) = LOWER(%s) LIMIT 1;",
            (preferred_group,),
        )
        row = cur.fetchone()
        if row:
            return row["id"]

    cur.execute("SELECT id FROM muscle_groups ORDER BY id ASC LIMIT 1;")
    fallback = cur.fetchone()
    if fallback:
        return fallback["id"]

    cur.execute(
        "INSERT INTO muscle_groups (name) VALUES (%s) RETURNING id;",
        (preferred_group or "Общее",),
    )
    return cur.fetchone()["id"]


def get_or_create_exercise_id(name: str, exercise_type: str = "compound") -> int:
    with DatabaseConnection() as conn:
        with conn.cursor() as cur:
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


def save_workout_set(
    exercise_id: int,
    weight_kg: float,
    reps: int,
    set_number: int = 1,
    user_id: int = 1,
    rpe: float | None = None,
    notes: str | None = None,
) -> dict:
    with DatabaseConnection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO workouts (user_id, notes) VALUES (%s, %s) RETURNING id;",
                (user_id, notes),
            )
            workout_id = cur.fetchone()["id"]

            cur.execute(
                """
                INSERT INTO workout_sets (workout_id, exercise_id, set_number, weight_kg, reps, rpe)
                VALUES (%s, %s, %s, %s, %s, %s)
                RETURNING id, workout_id, exercise_id, set_number, weight_kg, reps, rpe;
                """,
                (workout_id, exercise_id, set_number, weight_kg, reps, rpe),
            )
            return dict(cur.fetchone())


def save_parsed_workout(
    exercise_name: str,
    weight_kg: float,
    reps: int,
    sets: int,
    user_id: int = 1,
    notes: str | None = None,
) -> dict:
    with DatabaseConnection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id FROM exercises WHERE LOWER(name) = LOWER(%s);",
                (exercise_name,),
            )
            ex_row = cur.fetchone()
            if ex_row:
                exercise_id = ex_row["id"]
            else:
                muscle_group_id = _resolve_muscle_group_id(cur, exercise_name)
                cur.execute(
                    """
                    INSERT INTO exercises (name, muscle_group_id, exercise_type)
                    VALUES (%s, %s, 'compound')
                    RETURNING id;
                    """,
                    (exercise_name, muscle_group_id),
                )
                exercise_id = cur.fetchone()["id"]

            cur.execute(
                "INSERT INTO workouts (user_id, notes) VALUES (%s, %s) RETURNING id;",
                (user_id, notes),
            )
            workout_id = cur.fetchone()["id"]

            saved_sets = []
            for set_num in range(1, sets + 1):
                cur.execute(
                    """
                    INSERT INTO workout_sets (workout_id, exercise_id, set_number, weight_kg, reps)
                    VALUES (%s, %s, %s, %s, %s)
                    RETURNING id, workout_id, exercise_id, set_number, weight_kg, reps;
                    """,
                    (workout_id, exercise_id, set_num, weight_kg, reps),
                )
                saved_sets.append(dict(cur.fetchone()))

            return {
                "workout_id": workout_id,
                "exercise_id": exercise_id,
                "sets": saved_sets,
            }


def get_recent_metrics(limit: int = 5) -> list[dict]:
    with DatabaseConnection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, exercise_name, weight_kg, reps, tonnage, est_1rm, prev_weight_kg
                FROM v_set_metrics
                ORDER BY id DESC
                LIMIT %s;
                """,
                (limit,),
            )
            return [dict(row) for row in cur.fetchall()]
