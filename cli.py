"""Консольный прототип. Тренировка живёт в списке в памяти и пропадает после выхода."""

from core.calculator import best_epley, progression_hint, tonnage
from core.parser import parse_workout_line

session: list[dict] = []


def remember(item) -> dict:
    record = {
        "exercise": item.exercise,
        "weight": item.weight,
        "reps_per_set": list(item.reps_per_set),
        "tonnage": tonnage(item.weight, item.reps_per_set),
        "est_1rm": best_epley(item.weight, item.reps_per_set),
        "hint": progression_hint(item.weight, item.reps_per_set),
    }
    session.append(record)
    return record


def format_reps(reps_per_set: list[int]) -> str:
    if len(set(reps_per_set)) == 1:
        return f"{reps_per_set[0]} x {len(reps_per_set)}"
    return ", ".join(str(reps) for reps in reps_per_set)


def print_history() -> None:
    if not session:
        print("В этой сессии пока ничего нет.")
        return
    for number, record in enumerate(session, start=1):
        print(
            f"  {number}. {record['exercise']} | {record['weight']:g} кг | "
            f"повторения: {format_reps(record['reps_per_set'])}"
        )


def print_metrics() -> None:
    if not session:
        print("В этой сессии пока ничего нет.")
        return
    for number, record in enumerate(session, start=1):
        print(
            f"  {number}. {record['exercise']} | {record['weight']:g} кг | "
            f"тоннаж={record['tonnage']:g} | 1ПМ≈{record['est_1rm']:g}"
        )
        print(f"     {record['hint']}")


def run_cli() -> None:
    print("=== Gym Tracker ===")
    print("Вводи подходы. Примеры: 'Жим 80x4x4', 'Жим 80 на 6,5,4', 'Брусья +20x8x3'.")
    print("Команды: history — что ввели, metrics — тоннаж, 1ПМ и подсказка, выход — закрыть.")
    print("Записи хранятся только до закрытия программы.")

    while True:
        raw = input("\n> ").strip()
        if not raw:
            continue
        if raw.lower() in {"выход", "exit", "q"}:
            break
        if raw.lower() == "history":
            print_history()
            continue
        if raw.lower() in {"metrics", "метрики"}:
            print_metrics()
            continue

        try:
            item = parse_workout_line(raw)
        except ValueError as error:
            print(f"Ошибка ввода: {error}")
            continue

        record = remember(item)
        print(
            f"Записано: {record['exercise']} | {record['weight']:g} кг | "
            f"повторения: {format_reps(record['reps_per_set'])}"
        )
        print(f"Тоннаж: {record['tonnage']:g} кг. Оценочный 1ПМ: {record['est_1rm']:g} кг.")
        print(record["hint"])


if __name__ == "__main__":
    run_cli()
