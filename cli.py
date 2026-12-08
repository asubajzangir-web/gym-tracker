from core.parser import parse_workout_line
from db.repository import get_recent_metrics, save_parsed_workout

DEFAULT_ATHLETE_ID = 1

def print_metrics(limit: int = 5) -> None:
    rows = get_recent_metrics(athlete_id=DEFAULT_ATHLETE_ID, limit=limit)
    if not rows:
        print("В базе пока нет записей с метриками.")
        return
    for row in rows:
        print(
            f"  #{row['id']} | {row['exercise_name']} | "
            f"{row['weight_kg']} кг x {row['reps']} | "
            f"тоннаж={row['tonnage']} | 1RM={row['est_1rm']} | прошлый вес={row['prev_weight_kg']}"
        )

def run_cli() -> None:
    print("=== Gym Tracker CLI ===")
    print("Примеры: 'Жим 80 на 6,5,4' или 'Жим 80x4x4' или 'Брусья +20x8x3'.")
    print("Команды: 'metrics' — показать последние записи, 'выход' — завершить работу.")

    while True:
        raw = input("\n> ").strip()
        if not raw:
            continue
        if raw.lower() in {"выход", "exit", "q"}:
            break
        if raw.lower() in {"metrics", "метрики"}:
            print_metrics(5)
            continue

        try:
            item = parse_workout_line(raw)
            result = save_parsed_workout(
                exercise_name=item.exercise,
                weight_kg=item.weight,
                reps_list=item.reps_list,
                athlete_id=DEFAULT_ATHLETE_ID,
                notes=raw,
            )
            reps_text = ", ".join(str(r) for r in item.reps_list)
            print(
                f"Сохранено (workout_id={result['workout_id']}): "
                f"{item.exercise} | {item.weight} кг | подходы: [{reps_text}]"
            )
            print_metrics()
        except ValueError as e:
            print(f"Ошибка ввода: {e}")
        except Exception as e:
            print(f"Ошибка при работе с БД: {e}")

if __name__ == "__main__":
    run_cli()
