def tonnage(weight_kg: float, reps_per_set: list[int]) -> float:
    
    return round(weight_kg * sum(reps_per_set), 2)


def epley_1rm(weight_kg: float, reps: int) -> float:
    
    return round(weight_kg * (1 + reps / 30), 2)


def best_epley(weight_kg: float, reps_per_set: list[int]) -> float:
    
    return max(epley_1rm(weight_kg, reps) for reps in reps_per_set)


def progression_hint(weight_kg: float, reps_per_set: list[int]) -> str:
    
    drop = reps_per_set[0] - min(reps_per_set)
    if drop >= 2:
        return (
            f"Повторения просели на {drop} (с {reps_per_set[0]} до {min(reps_per_set)}). "
            f"Оставь {weight_kg:g} кг и выровняй подходы."
        )
    next_weight = round(weight_kg + 2.5, 2)
    return f"Подходы ровные. В следующий раз попробуй {next_weight:g} кг."
   



