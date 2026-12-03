"""
FastAPI REST API для Gym Tracker.

Эндпойнты:
- POST /users/register — регистрация (admin может создавать trainer/admin, trainer может создавать athlete)
- GET /users/me — информация о текущем пользователе
- GET /users — список пользователей (admin)
- POST /trainers/{trainer_id}/athletes/{athlete_id} — привязка атлета к тренеру
- GET /trainers/{trainer_id}/athletes — список атлетов тренера

- POST /sessions — создать тренировочную сессию
- GET /sessions — список сессий атлета
- GET /sessions/{session_id} — детали сессии
- POST /sessions/{session_id}/complete — завершить сессию

- POST /sessions/{session_id}/sets — добавить подход в сессию
- GET /sessions/{session_id}/sets — все подходы сессии

- GET /progression/{exercise_name} — рекомендация по прогрессии для упражнения
- GET /metrics — последние метрики атлета
"""

from fastapi import FastAPI, HTTPException, Query, Path, Body
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

from db import repository as repo
from core.progression import calculate_progression
from core.permissions import Actor, can_manage_athlete, is_admin, require_manage_athlete


app = FastAPI(
    title="Gym Tracker API",
    description="Трекер тренировок с умной прогрессией нагрузок",
    version="1.0.0",
)


# ==================== МОДЕЛИ ====================

class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    full_name: str = Field(..., min_length=1, max_length=200)
    role: str = Field(..., pattern="^(athlete|trainer|admin)$")


class UserResponse(BaseModel):
    id: int
    username: str
    full_name: str
    role: str


class SessionCreate(BaseModel):
    athlete_id: int
    notes: Optional[str] = None


class SessionResponse(BaseModel):
    id: int
    athlete_id: int
    workout_date: datetime
    status: str
    notes: Optional[str] = None
    cycle_id: Optional[int] = None


class SetCreate(BaseModel):
    exercise_name: str = Field(..., min_length=1)
    weight_kg: float = Field(..., ge=0, le=1000)
    reps: int = Field(..., ge=1, le=100)
    rpe: Optional[float] = Field(None, ge=1, le=10)


class SetResponse(BaseModel):
    id: int
    workout_id: int
    exercise_id: int
    exercise_name: str
    set_number: int
    weight_kg: float
    reps: int
    rpe: Optional[float]


class ProgressionRequest(BaseModel):
    reps_list: list[int] = Field(..., min_length=1, max_length=20)
    weight_kg: float = Field(..., ge=0)
    target_reps_min: int = Field(5, ge=1, le=20)
    target_reps_max: int = Field(8, ge=1, le=50)


# ==================== ХЕЛПЕРЫ ====================

def get_current_user_id() -> int:
    """
    Временная заглушка для аутентификации.
    В продакшене здесь будет JWT/OAuth2 и извлечение user_id из токена.
    """
    # TODO: Добавить настоящую аутентификацию
    return 1  # athlete_alex по умолчанию для демо


def get_current_user() -> Actor:
    """Получить текущего пользователя как Actor для проверки прав"""
    user_id = get_current_user_id()
    user = repo.get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=401, detail="Пользователь не найден")
    return Actor(id=user.id, role=user.role)


def require_role(user: Actor, allowed_roles: list[str]):
    """Проверка, что роль пользователя входит в список разрешённых"""
    if user.role not in allowed_roles:
        raise HTTPException(
            status_code=403,
            detail=f"Доступ запрещён. Требуется роль: {', '.join(allowed_roles)}"
        )


# ==================== ЭНДПОЙНТЫ: ПОЛЬЗОВАТЕЛИ ====================

@app.post("/users/register", response_model=UserResponse, tags=["Users"])
def register_user(data: UserCreate):
    """
    Регистрация нового пользователя.

    Права:
    - admin может создавать любые роли
    - trainer может создавать только athlete
    - athlete не может регистрировать других
    """
    current = get_current_user()

    # Проверка прав
    if data.role in ('trainer', 'admin') and not is_admin(current):
        raise HTTPException(status_code=403, detail="Только admin может создавать тренеров и админов")

    if data.role == 'athlete' and current.role not in ('admin', 'trainer'):
        raise HTTPException(status_code=403, detail="Только admin или trainer могут регистрировать атлетов")

    try:
        user = repo.create_user(data.username, data.full_name, data.role)
        return UserResponse(**user.__dict__)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/users/me", response_model=UserResponse, tags=["Users"])
def get_current_user_info():
    """Информация о текущем пользователе"""
    user_id = get_current_user_id()
    user = repo.get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Пользователь не найден")
    return UserResponse(**user.__dict__)


@app.get("/users", response_model=list[UserResponse], tags=["Users"])
def list_users(role: Optional[str] = Query(None, pattern="^(athlete|trainer|admin)$")):
    """
    Список пользователей (только для admin).
    Можно фильтровать по роли.
    """
    current = get_current_user()
    require_role(current, ['admin'])

    users = repo.list_users(role=role)
    return [UserResponse(**u.__dict__) for u in users]


# ==================== ЭНДПОЙНТЫ: СВЯЗИ ТРЕНЕР ↔ АТЛЕТ ====================

@app.post("/trainers/{trainer_id}/athletes/{athlete_id}", tags=["Trainers"])
def assign_athlete_to_trainer(
    trainer_id: int = Path(..., ge=1),
    athlete_id: int = Path(..., ge=1),
):
    """
    Привязать атлета к тренеру.

    Права: только admin или сам trainer может назначать себе атлетов.
    """
    current = get_current_user()

    if not is_admin(current) and current.id != trainer_id:
        raise HTTPException(status_code=403, detail="Можно назначать атлетов только себе")

    try:
        repo.assign_trainer_to_athlete(trainer_id, athlete_id)
        return {"message": f"Атлет {athlete_id} назначен тренеру {trainer_id}"}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/trainers/{trainer_id}/athletes", response_model=list[UserResponse], tags=["Trainers"])
def get_trainer_athletes(trainer_id: int = Path(..., ge=1)):
    """
    Список атлетов конкретного тренера.

    Права: admin или сам trainer.
    """
    current = get_current_user()

    if not is_admin(current) and current.id != trainer_id:
        raise HTTPException(status_code=403, detail="Можно смотреть только своих атлетов")

    athletes = repo.get_athletes_by_trainer(trainer_id)
    return [UserResponse(**a.__dict__) for a in athletes]


# ==================== ЭНДПОЙНТЫ: ТРЕНИРОВОЧНЫЕ СЕССИИ ====================

@app.post("/sessions", response_model=SessionResponse, tags=["Sessions"])
def create_session(data: SessionCreate):
    """
    Создать новую тренировочную сессию.

    Права: athlete создаёт себе, trainer создаёт своим атлетам, admin — всем.
    """
    current = get_current_user()

    try:
        require_manage_athlete(current, data.athlete_id)
    except Exception as e:
        raise HTTPException(status_code=403, detail=str(e))

    session = repo.create_training_session(data.athlete_id, data.notes)
    return SessionResponse(**session.__dict__)


@app.get("/sessions", response_model=list[SessionResponse], tags=["Sessions"])
def list_sessions(
    athlete_id: int = Query(..., ge=1),
    limit: int = Query(20, ge=1, le=100),
    status: Optional[str] = Query(None, pattern="^(in_progress|completed|cancelled)$"),
):
    """
    Список тренировочных сессий конкретного атлета.

    Права: athlete смотрит свои, trainer — своих атлетов, admin — всех.
    """
    current = get_current_user()

    try:
        require_manage_athlete(current, athlete_id)
    except Exception as e:
        raise HTTPException(status_code=403, detail=str(e))

    sessions = repo.list_training_sessions(athlete_id, limit=limit, status=status)
    return [SessionResponse(**s.__dict__) for s in sessions]


@app.get("/sessions/{session_id}", response_model=SessionResponse, tags=["Sessions"])
def get_session(session_id: int = Path(..., ge=1)):
    """
    Детали конкретной тренировочной сессии.

    Права: проверяется athlete_id сессии.
    """
    current = get_current_user()

    session = repo.get_training_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Сессия не найдена")

    try:
        require_manage_athlete(current, session.athlete_id)
    except Exception as e:
        raise HTTPException(status_code=403, detail=str(e))

    return SessionResponse(**session.__dict__)


@app.post("/sessions/{session_id}/complete", tags=["Sessions"])
def complete_session(session_id: int = Path(..., ge=1)):
    """
    Завершить тренировочную сессию (изменить статус на 'completed').

    Права: только athlete, которому принадлежит сессия.
    """
    current = get_current_user()

    session = repo.get_training_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Сессия не найдена")

    if current.id != session.athlete_id:
        raise HTTPException(status_code=403, detail="Завершить можно только свою сессию")

    try:
        repo.complete_training_session(session_id, session.athlete_id)
        return {"message": f"Сессия {session_id} завершена"}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ==================== ЭНДПОЙНТЫ: ПОДХОДЫ ====================

@app.post("/sessions/{session_id}/sets", response_model=SetResponse, tags=["Sets"])
def add_set(session_id: int = Path(..., ge=1), data: SetCreate = Body(...)):
    """
    Добавить подход к тренировочной сессии.

    Права: только athlete, которому принадлежит сессия.
    """
    current = get_current_user()

    session = repo.get_training_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Сессия не найдена")

    if current.id != session.athlete_id:
        raise HTTPException(status_code=403, detail="Добавлять подходы можно только в свою сессию")

    if session.status != 'in_progress':
        raise HTTPException(status_code=400, detail="Сессия уже завершена")

    workout_set = repo.add_set_to_session(
        session_id,
        data.exercise_name,
        data.weight_kg,
        data.reps,
        data.rpe,
    )
    return SetResponse(**workout_set.__dict__)


@app.get("/sessions/{session_id}/sets", response_model=list[SetResponse], tags=["Sets"])
def get_session_sets(session_id: int = Path(..., ge=1)):
    """
    Все подходы конкретной тренировочной сессии.

    Права: проверяется athlete_id сессии.
    """
    current = get_current_user()

    session = repo.get_training_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Сессия не найдена")

    try:
        require_manage_athlete(current, session.athlete_id)
    except Exception as e:
        raise HTTPException(status_code=403, detail=str(e))

    sets = repo.get_session_sets(session_id)
    return [SetResponse(**s.__dict__) for s in sets]


# ==================== ЭНДПОЙНТЫ: ПРОГРЕССИЯ И МЕТРИКИ ====================

@app.post("/progression/{exercise_name}", tags=["Progression"])
def get_progression_recommendation(
    exercise_name: str = Path(..., min_length=1),
    data: ProgressionRequest = Body(...),
):
    """
    Получить рекомендацию по прогрессии для упражнения.

    Анализирует историю выполнения упражнения текущим атлетом
    и выдаёт вердикт: повышать вес, добирать повторы или разгружаться.
    """
    current = get_current_user()

    if current.role != 'athlete':
        raise HTTPException(status_code=403, detail="Прогрессия доступна только атлетам")

    recommendation = calculate_progression(
        athlete_id=current.id,
        exercise_name=exercise_name,
        current_reps_list=data.reps_list,
        current_weight=data.weight_kg,
        target_reps_min=data.target_reps_min,
        target_reps_max=data.target_reps_max,
    )

    return recommendation.to_dict()


@app.get("/metrics", tags=["Metrics"])
def get_athlete_metrics(
    athlete_id: int = Query(..., ge=1),
    limit: int = Query(10, ge=1, le=100),
):
    """
    Последние метрики конкретного атлета (тоннаж, 1RM).

    Права: athlete смотрит свои, trainer — своих атлетов, admin — всех.
    """
    current = get_current_user()

    try:
        require_manage_athlete(current, athlete_id)
    except Exception as e:
        raise HTTPException(status_code=403, detail=str(e))

    metrics = repo.get_recent_metrics(athlete_id, limit=limit)
    return metrics


# ==================== ЭНДПОЙНТЫ: ЗДОРОВЬЕ ====================

@app.get("/health", tags=["Health"])
def health_check():
    """Проверка здоровья API"""
    return {"status": "ok", "service": "gym-tracker"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
