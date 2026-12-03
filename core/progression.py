"""
Движок прогрессии нагрузок — умные рекомендации на основе истории тренировок.

Логика:
- Анализирует последние N сессий по упражнению конкретного атлета
- Определяет целевой диапазон повторений (3-5 для силы, 8-12 для гипертрофии)
- Выдаёт рекомендацию: повысить вес, добрать повторы или разгрузиться
"""

from dataclasses import dataclass
from typing import Optional
from db.repository import ExerciseHistory


@dataclass
class ProgressionRecommendation:
    """Рекомендация по прогрессии нагрузок"""
    verdict: str  # 'increase_weight', 'keep_weight', 'deload', 'first_time'
    next_weight: Optional[float]
    current_weight: float
    target_reps_min: int
    target_reps_max: int
    reason: str

    def to_dict(self) -> dict:
        return {
            "verdict": self.verdict,
            "next_weight": self.next_weight,
            "current_weight": self.current_weight,
            "target_reps_range": f"{self.target_reps_min}-{self.target_reps_max}",
            "reason": self.reason,
        }


class ProgressionEngine:
    """
    Движок расчёта прогрессии нагрузок.

    Правила:
    1. Если истории нет — начинай с консервативного веса
    2. Если все подходы в целевом диапазоне — повышай вес
    3. Если есть просадка (разброс ≥2 повторения) — оставь вес, добирай повторы
    4. Если прогресс застопорился (3+ тренировки без роста) — разгрузка
    """

    def __init__(
        self,
        target_reps_min: int = 5,
        target_reps_max: int = 8,
        weight_step: float = 2.5,
        lookback_sessions: int = 5,
    ):
        self.target_reps_min = target_reps_min
        self.target_reps_max = target_reps_max
        self.weight_step = weight_step
        self.lookback_sessions = lookback_sessions

    def analyze(
        self,
        history: list[ExerciseHistory],
        current_reps_list: list[int],
        current_weight: float,
    ) -> ProgressionRecommendation:
        """
        Проанализировать историю и дать рекомендацию.

        Args:
            history: история выполнения упражнения (отсортирована по дате DESC)
            current_reps_list: только что выполненные подходы (список повторений)
            current_weight: вес, с которым работали сейчас
        """
        # Случай 1: первая тренировка по упражнению
        if not history:
            return ProgressionRecommendation(
                verdict="first_time",
                next_weight=None,
                current_weight=current_weight,
                target_reps_min=self.target_reps_min,
                target_reps_max=self.target_reps_max,
                reason=f"Первая тренировка. В следующий раз старайся держаться в диапазоне {self.target_reps_min}-{self.target_reps_max} повторений.",
            )

        # Анализ текущих подходов
        min_reps = min(current_reps_list)
        max_reps = max(current_reps_list)
        avg_reps = sum(current_reps_list) / len(current_reps_list)
        drop = max_reps - min_reps

        # Случай 2: сильная просадка (разброс ≥2 повторения)
        if drop >= 2:
            return ProgressionRecommendation(
                verdict="keep_weight",
                next_weight=current_weight,
                current_weight=current_weight,
                target_reps_min=self.target_reps_min,
                target_reps_max=self.target_reps_max,
                reason=f"Повторения просели на {drop} (с {max_reps} до {min_reps}). "
                       f"Оставь {current_weight:g} кг и выровняй подходы — стабильность важнее.",
            )

        # Случай 3: все подходы выше целевого диапазона — повышай вес
        if min_reps > self.target_reps_max:
            next_weight = round(current_weight + self.weight_step, 2)
            return ProgressionRecommendation(
                verdict="increase_weight",
                next_weight=next_weight,
                current_weight=current_weight,
                target_reps_min=self.target_reps_min,
                target_reps_max=self.target_reps_max,
                reason=f"Все подходы выше {self.target_reps_max} повторений ({min_reps}-{max_reps}). "
                       f"Повышай вес до {next_weight:g} кг и работай в целевом диапазоне {self.target_reps_min}-{self.target_reps_max}.",
            )

        # Случай 4: подходы стабильны и в целевом диапазоне — можно повышать
        if min_reps >= self.target_reps_min and max_reps <= self.target_reps_max and drop <= 1:
            next_weight = round(current_weight + self.weight_step, 2)
            return ProgressionRecommendation(
                verdict="increase_weight",
                next_weight=next_weight,
                current_weight=current_weight,
                target_reps_min=self.target_reps_min,
                target_reps_max=self.target_reps_max,
                reason=f"Подходы стабильны ({min_reps}-{max_reps}) и в целевом диапазоне. "
                       f"В следующий раз попробуй {next_weight:g} кг.",
            )

        # Случай 5: проверка застоя (3+ тренировки на одном весе без прогресса)
        if self._is_stalled(history, current_weight):
            deload_weight = round(current_weight * 0.9, 2)
            return ProgressionRecommendation(
                verdict="deload",
                next_weight=deload_weight,
                current_weight=current_weight,
                target_reps_min=self.target_reps_min,
                target_reps_max=self.target_reps_max,
                reason=f"Застой: {current_weight:g} кг держится {self._count_same_weight_sessions(history, current_weight)} тренировок без роста. "
                       f"Сделай разгрузку до {deload_weight:g} кг на 1-2 недели, потом возвращайся.",
            )

        # Случай 6: подходы ниже целевого диапазона — добирай повторы
        return ProgressionRecommendation(
            verdict="keep_weight",
            next_weight=current_weight,
            current_weight=current_weight,
            target_reps_min=self.target_reps_min,
            target_reps_max=self.target_reps_max,
            reason=f"Подходы ({min_reps}-{max_reps}) ниже целевого диапазона {self.target_reps_min}-{self.target_reps_max}. "
                   f"Оставь {current_weight:g} кг и добери повторения до диапазона.",
        )

    def _is_stalled(self, history: list[ExerciseHistory], current_weight: float) -> bool:
        """Проверка застоя: 3+ тренировки на одном весе без прогресса"""
        same_weight_count = self._count_same_weight_sessions(history, current_weight)
        return same_weight_count >= 3

    def _count_same_weight_sessions(self, history: list[ExerciseHistory], weight: float) -> int:
        """Сколько последних тренировок было с этим весом"""
        count = 0
        seen_dates = set()

        for record in history:
            # Группируем по дате (одна тренировка может иметь несколько подходов)
            date_key = record.workout_date.date()
            if date_key in seen_dates:
                continue
            seen_dates.add(date_key)

            if abs(record.weight_kg - weight) < 0.1:  # допуск на округление
                count += 1
            else:
                break  # как только встретили другой вес — останавливаемся

        return count


def calculate_progression(
    athlete_id: int,
    exercise_name: str,
    current_reps_list: list[int],
    current_weight: float,
    target_reps_min: int = 5,
    target_reps_max: int = 8,
) -> ProgressionRecommendation:
    """
    Вспомогательная функция для быстрого расчёта прогрессии.

    Загружает историю из БД и возвращает рекомендацию.
    """
    from db.repository import get_exercise_history

    history = get_exercise_history(athlete_id, exercise_name, limit=50)
    engine = ProgressionEngine(
        target_reps_min=target_reps_min,
        target_reps_max=target_reps_max,
        weight_step=2.5,
        lookback_sessions=5,
    )
    return engine.analyze(history, current_reps_list, current_weight)
