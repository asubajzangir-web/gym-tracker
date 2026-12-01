from db.connection import DatabaseConnection

MUSCLE_KEYWORDS = {
    "Ноги": ("присед", "ног", "румын", "икр", "выпад", "squat", "leg"),
    "Грудь": ("жим", "брусь", "груд", "bench", "dips"),
    "Спина": ("тяг", "подтяг", "спин", "deadlift", "pull"),
    "Плечи": ("армейс", "мах", "плеч", "ohp"),
    "Руки": ("бицепс", "трицепс", "молот", "француз", "рук"),
}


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

    cur.execute("SELECT id FROM muscle_groups ORDER BY id ASC LIMIT 1;")
    row = cur.fetchone()
    if row:
        return row["id"]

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


def save_parsed_workout(
    exercise_name: str,
    weight_kg: float,
    reps_list: list[int],
    athlete_id: int = 1,
    notes: str | None = None,
) -> dict:
    with DatabaseConnection() as conn:
        with conn.cursor() as cur:
            exercise_id = get_or_create_exercise_id(cur, exercise_name)

            cur.execute(
                "INSERT INTO workouts (athlete_id, notes) VALUES (%s, %s) RETURNING id;",
                (athlete_id, notes),
            )
            workout_id = cur.fetchone()["id"]

            saved_sets = []
            for set_num, reps in enumerate(reps_list, start=1):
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
