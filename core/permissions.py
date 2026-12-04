

from dataclasses import dataclass

ROLES = ("athlete", "trainer", "admin")

class PermissionDenied(Exception):
    pass


@dataclass(frozen=True)
class Actor:
    id: int
    role: str

    def __post_init__(self):
        if self.role not in ROLES:
            raise ValueError(f"Неизвестная роль: {self.role!r}")

def normalize_links(coach_athlete_links: dict[int, set[int]] | None) -> dict[int, set[int]]:
    links = coach_athlete_links or {}
    return {int(coach): set(athletes) for coach, athletes in links.items()}

def is_admin(actor: Actor) -> bool:
    return actor.role == "admin"

def can_assign_pair(trainer: Actor, athlete: Actor) -> bool:
    return (
        trainer.role == "trainer"
        and athlete.role == "athlete"
        and trainer.id != athlete.id
    )

def can_manage_athlete(actor: Actor, athlete_id: int, coach_athlete_links: dict[int, set[int]] | None = None) -> bool:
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
    return is_admin(actor)

def filter_visible_athlete_ids(actor: Actor, all_athlete_ids: list[int], coach_athlete_links: dict[int, set[int]] | None = None) -> list[int]:

    return [
        athlete_id
        for athlete_id in all_athlete_ids
        if can_manage_athlete(actor, athlete_id, coach_athlete_links)
    ]
