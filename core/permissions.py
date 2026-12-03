"""Права доступа по ролям. Чистые функции без БД и без ввода-вывода.

Модуль не знает, откуда пришли пользователи и связи тренер-атлет:
репозиторий загружает их и передаёт сюда. Так правила проверяются
в одном месте и легко тестируются без PostgreSQL.
"""

from dataclasses import dataclass

ROLES = ("athlete", "coach", "admin")


class PermissionDenied(Exception):
    """Действие запрещено для этой роли или связки."""


@dataclass(frozen=True)
class Actor:
    id: int
    role: str

    def __post_init__(self):
        if self.role not in ROLES:
            raise ValueError(f"Неизвестная роль: {self.role!r}")


def normalize_links(coach_athlete_links: dict[int, set[int]] | None) -> dict[int, set[int]]:
    """Приводит связи к виду {coach_id: {athlete_id, ...}}."""
    links = coach_athlete_links or {}
    return {int(coach): set(athletes) for coach, athletes in links.items()}


def is_admin(actor: Actor) -> bool:
    return actor.role == "admin"


def can_assign_pair(coach: Actor, athlete: Actor) -> bool:
    """Тренеру можно назначить только атлета, и не самого себя."""
    return (
        coach.role == "coach"
        and athlete.role == "athlete"
        and coach.id != athlete.id
    )


def can_manage_athlete(actor: Actor, athlete_id: int, coach_athlete_links: dict[int, set[int]] | None = None) -> bool:
    """Может ли actor работать с данными атлета athlete_id."""
    if is_admin(actor):
        return True
    if actor.role == "athlete":
        return actor.id == athlete_id
    links = normalize_links(coach_athlete_links)
    return athlete_id in links.get(actor.id, set())


def require_manage_athlete(actor: Actor, athlete_id: int, coach_athlete_links: dict[int, set[int]] | None = None) -> None:
    if not can_manage_athlete(actor, athlete_id, coach_athlete_links):
        raise PermissionDenied(
            f"Пользователь {actor.id} ({actor.role}) не может работать с атлетом {athlete_id}"
        )


def can_view_all_metrics(actor: Actor) -> bool:
    """Просмотр метрик всех атлетов: только админ."""
    return is_admin(actor)


def filter_visible_athlete_ids(actor: Actor, all_athlete_ids: list[int], coach_athlete_links: dict[int, set[int]] | None = None) -> list[int]:
    """Оставляет только тех атлетов, чьи данные actor вправе видеть."""
    return [
        athlete_id
        for athlete_id in all_athlete_ids
        if can_manage_athlete(actor, athlete_id, coach_athlete_links)
    ]
