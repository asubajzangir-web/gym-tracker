import re
from dataclasses import dataclass
from .aliases import EXERCISE_ALIASES



@dataclass
class ParsedSet:
    exercise: str
    weight: float
    reps_list: list[int]

    @property
    def sets(self) -> int:
        return len(self.reps_list)

 
LINE_PATTERN = re.compile(
    r"^(?P<name>[а-яА-ЯёЁa-zA-Z\s\-]+?)\s+"
    r"\+?(?P<weight>\d+(?:[.,]\d+)?)"
    r"(?:\s*(?:на|[xх*])\s*(?P<tail>.+))?$"
)


def normalize_exercise_name(raw_name: str) -> str:
    cleaned = " ".join(raw_name.strip().lower().split())
    return EXERCISE_ALIASES.get(cleaned, raw_name.strip().capitalize())


def _parse_reps_list(tail: str | None) -> list[int]:
    if not tail:
        return [1]

    text = tail.strip().lower()

    # Разные повторения по подходам: "6,5,4" или "6, 5, 4"
    if "," in text:
        parts = [p.strip() for p in text.split(",")]
        if not parts or not all(p.isdigit() for p in parts):
            raise ValueError("Пример списка повторений: 'Жим 80 на 6,5,4'")
        return [int(p) for p in parts]

    # Одинаковые повторения/подходы через x: "5x3" -> [5, 5, 5], "5" -> [5]
    parts = [p.strip() for p in re.split(r"[xх*]", text)]
    if all(p.isdigit() for p in parts):
        if len(parts) == 1:
            return [int(parts[0])]
        if len(parts) == 2:
            reps, sets = int(parts[0]), int(parts[1])
            return [reps] * sets

    raise ValueError("Используй формат 'Жим 80 на 6,5,4' или 'Жим 80x5x3'")


def parse_workout_line(line: str) -> ParsedSet:
    if not line or not line.strip():
        raise ValueError("Пустая строка. Пример: 'Жим 80 на 6,5,4'")

    match = LINE_PATTERN.match(line.strip())
    if not match:
        raise ValueError("Формат: '<Упражнение> <вес> на <6,5,4>' или '<Упражнение> <вес>x<повторы>x<подходы>'")

    exercise = normalize_exercise_name(match.group("name"))
    weight = float(match.group("weight").replace(",", "."))
    reps_list = _parse_reps_list(match.group("tail"))

    if weight < 0 or any(r <= 0 for r in reps_list) or not (1 <= len(reps_list) <= 30):
        raise ValueError("Вес не может быть отрицательным, а повторений/подходов должно быть от 1 до 30")

    if weight > 1000 or any(r > 100 for r in reps_list):
        raise ValueError("Слишком большие значения (лимит: вес до 1000 кг, повторения до 100)")

    return ParsedSet(exercise=exercise, weight=weight, reps_list=reps_list)



