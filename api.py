

from contextvars import ContextVar

from fastapi import FastAPI, HTTPException, Query, Path, Body, Request
from fastapi.openapi.utils import get_openapi
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime, date
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from starlette.concurrency import run_in_threadpool

from db import repository as repo
from core.auth import create_access_token, hash_password, verify_access_token, verify_password
from core.progression import calculate_progression
from core.permissions import Actor, can_manage_athlete, is_admin, require_manage_athlete, require_manage_cycle, require_manage_trainer, PermissionDenied

app = FastAPI(
    title="Gym Tracker API",
    description="Трекер тренировок с умной прогрессией нагрузок",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

_current_actor: ContextVar[Actor | None] = ContextVar("current_actor", default=None)
_public_paths = {"/health", "/auth/login", "/docs", "/docs/oauth2-redirect", "/redoc", "/openapi.json"}


@app.middleware("http")
async def authenticate_request(request: Request, call_next):
    if request.url.path in _public_paths or request.method == "OPTIONS":
        return await call_next(request)

    authorization = request.headers.get("Authorization", "")
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        return JSONResponse(
            status_code=401,
            content={"detail": "Требуется Bearer-токен"},
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        user_id = verify_access_token(token)
    except RuntimeError as exc:
        return JSONResponse(status_code=503, content={"detail": str(exc)})
    except ValueError:
        return JSONResponse(
            status_code=401,
            content={"detail": "Токен недействителен или истёк"},
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = await run_in_threadpool(repo.get_user_by_id, user_id)
    if not user:
        return JSONResponse(
            status_code=401,
            content={"detail": "Пользователь токена не найден"},
            headers={"WWW-Authenticate": "Bearer"},
        )

    context_token = _current_actor.set(Actor(id=user.id, role=user.role))
    try:
        return await call_next(request)
    finally:
        _current_actor.reset(context_token)

# ==================== МОДЕЛИ ====================

class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    full_name: str = Field(..., min_length=1, max_length=200)
    role: str = Field(..., pattern="^(athlete|trainer|admin)$")
    password: str = Field(..., min_length=8, max_length=128)

class LoginRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=1, max_length=128)

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int

class UserResponse(BaseModel):
    id: int
    username: str
    full_name: str
    role: str

class SessionCreate(BaseModel):
    athlete_id: int
    notes: Optional[str] = None
    cycle_id: Optional[int] = Field(None, ge=1)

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

class CycleCreate(BaseModel):
    athlete_id: int = Field(..., ge=1)
    trainer_id: Optional[int] = Field(None, ge=1)
    title: str = Field(..., min_length=1, max_length=200)
    starts_on: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    ends_on: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    notes: Optional[str] = None

class CycleResponse(BaseModel):
    id: int
    athlete_id: int
    trainer_id: int
    title: str
    starts_on: date
    ends_on: date
    notes: Optional[str] = None

class TargetCreate(BaseModel):
    exercise_id: int = Field(..., ge=1)
    target_weight: float = Field(..., ge=0)
    target_reps: int = Field(..., ge=1, le=100)
    target_sets: int = Field(..., ge=1, le=50)
    recommendation: Optional[str] = None

class TargetResponse(BaseModel):
    id: int
    cycle_id: int
    exercise_id: int
    target_weight: float
    target_reps: int
    target_sets: int
    recommendation: Optional[str] = None

class PlanFactResponse(BaseModel):
    cycle_id: int
    exercise_id: int
    exercise_name: str
    target_weight: float
    target_reps: int
    target_sets: int
    fact_workouts: int
    fact_total_sets: int
    fact_max_weight: Optional[float] = None
    fact_max_reps: Optional[int] = None
    fact_best_est_1rm: Optional[float] = None
    fact_avg_weight: Optional[float] = None
    weight_progress_pct: Optional[float] = None

# ==================== ХЕЛПЕРЫ ====================

def get_current_user_id() -> int:
    actor = _current_actor.get()
    if actor is None:
        raise HTTPException(status_code=401, detail="Требуется аутентификация")
    return actor.id

def get_current_user() -> Actor:
    actor = _current_actor.get()
    if actor is None:
        raise HTTPException(status_code=401, detail="Требуется аутентификация")
    return actor

def require_role(user: Actor, allowed_roles: list[str]):

    if user.role not in allowed_roles:
        raise HTTPException(
            status_code=403,
            detail=f"Доступ запрещён. Требуется роль: {', '.join(allowed_roles)}"
        )

# ==================== ЭНДПОЙНТЫ: ПОЛЬЗОВАТЕЛИ ====================

@app.post("/auth/login", response_model=TokenResponse, tags=["Auth"])
def login(data: LoginRequest):
    credentials = repo.get_user_credentials(data.username)
    if not credentials or not verify_password(data.password, credentials.get("password_hash")):
        raise HTTPException(status_code=401, detail="Неверный логин или пароль")
    try:
        token, ttl = create_access_token(credentials["id"])
    except (RuntimeError, ValueError) as e:
        raise HTTPException(status_code=503, detail=str(e))
    return TokenResponse(access_token=token, expires_in=ttl)

@app.post("/users/register", response_model=UserResponse, tags=["Users"])
def register_user(data: UserCreate):

    current = get_current_user()

    # Проверка прав
    if data.role in ('trainer', 'admin') and not is_admin(current):
        raise HTTPException(status_code=403, detail="Только admin может создавать тренеров и админов")

    if data.role == 'athlete' and current.role not in ('admin', 'trainer'):
        raise HTTPException(status_code=403, detail="Только admin или trainer могут регистрировать атлетов")

    try:
        user = repo.create_user(data.username, data.full_name, data.role, hash_password(data.password))
        return UserResponse(**user.__dict__)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/users/me", response_model=UserResponse, tags=["Users"])
def get_current_user_info():
    user_id = get_current_user_id()
    user = repo.get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Пользователь не найден")
    return UserResponse(**user.__dict__)

@app.get("/users", response_model=list[UserResponse], tags=["Users"])
def list_users(role: Optional[str] = Query(None, pattern="^(athlete|trainer|admin)$")):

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

    current = get_current_user()

    try:
        require_manage_trainer(current, trainer_id)
    except PermissionDenied as e:
        raise HTTPException(status_code=403, detail=str(e))

    try:
        repo.assign_trainer_to_athlete(trainer_id, athlete_id)
        return {"message": f"Атлет {athlete_id} назначен тренеру {trainer_id}"}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/trainers/{trainer_id}/athletes", response_model=list[UserResponse], tags=["Trainers"])
def get_trainer_athletes(trainer_id: int = Path(..., ge=1)):

    current = get_current_user()

    try:
        require_manage_trainer(current, trainer_id)
    except PermissionDenied as e:
        raise HTTPException(status_code=403, detail=str(e))

    athletes = repo.get_athletes_by_trainer(trainer_id)
    return [UserResponse(**a.__dict__) for a in athletes]

# ==================== ЭНДПОЙНТЫ: ТРЕНИРОВОЧНЫЕ СЕССИИ ====================

@app.post("/sessions", response_model=SessionResponse, tags=["Sessions"])
def create_session(data: SessionCreate):

    current = get_current_user()

    try:
        require_manage_athlete(current, data.athlete_id)
    except Exception as e:
        raise HTTPException(status_code=403, detail=str(e))

    if data.cycle_id is not None:
        cycle = repo.get_training_cycle(data.cycle_id)
        if not cycle:
            raise HTTPException(status_code=404, detail="Тренировочный цикл не найден")
        if cycle["athlete_id"] != data.athlete_id:
            raise HTTPException(status_code=400, detail="Цикл должен принадлежать тому же атлету, что и сессия")

    session = repo.create_training_session(
        athlete_id=data.athlete_id,
        notes=data.notes,
        cycle_id=data.cycle_id,
    )
    return SessionResponse(**session.__dict__)

@app.get("/sessions", response_model=list[SessionResponse], tags=["Sessions"])
def list_sessions(
    athlete_id: int = Query(..., ge=1),
    limit: int = Query(20, ge=1, le=100),
    status: Optional[str] = Query(None, pattern="^(in_progress|completed|cancelled)$"),
):

    current = get_current_user()

    try:
        require_manage_athlete(current, athlete_id)
    except Exception as e:
        raise HTTPException(status_code=403, detail=str(e))

    sessions = repo.list_training_sessions(athlete_id, limit=limit, status=status)
    return [SessionResponse(**s.__dict__) for s in sessions]

@app.get("/sessions/{session_id}", response_model=SessionResponse, tags=["Sessions"])
def get_session(session_id: int = Path(..., ge=1)):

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

    current = get_current_user()

    try:
        require_manage_athlete(current, athlete_id)
    except Exception as e:
        raise HTTPException(status_code=403, detail=str(e))

    metrics = repo.get_recent_metrics(athlete_id, limit=limit)
    return metrics

# ==================== ЭНДПОЙНТЫ: ТРЕНИРОВОЧНЫЕ ЦИКЛЫ ====================

@app.post("/cycles", response_model=CycleResponse, tags=["Cycles"])
def create_cycle(data: CycleCreate):
    current = get_current_user()
    require_role(current, ["trainer", "admin"])
    try:
        require_manage_athlete(current, data.athlete_id)
    except PermissionDenied as e:
        raise HTTPException(status_code=403, detail=str(e))
    if current.role == "trainer":
        if data.trainer_id is not None and data.trainer_id != current.id:
            raise HTTPException(status_code=403, detail="Тренер может создавать цикл только от своего имени")
        trainer_id = current.id
    else:
        if data.trainer_id is None:
            raise HTTPException(status_code=400, detail="Для создания цикла администратором укажите trainer_id")
        trainer = repo.get_user_by_id(data.trainer_id)
        if not trainer or trainer.role != "trainer":
            raise HTTPException(status_code=400, detail="trainer_id должен принадлежать пользователю с ролью trainer")
        if not repo.is_trainer_of(data.trainer_id, data.athlete_id):
            raise HTTPException(status_code=400, detail="Указанный атлет не назначен этому тренеру")
        trainer_id = data.trainer_id
    try:
        row = repo.create_training_cycle(data.athlete_id, trainer_id, data.title, data.starts_on, data.ends_on, data.notes)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    return CycleResponse(**row)

@app.get("/cycles", response_model=list[CycleResponse], tags=["Cycles"])
def list_cycles(athlete_id: Optional[int] = Query(None, ge=1), limit: int = Query(20, ge=1, le=100)):
    current = get_current_user()
    if current.role == "trainer":
        cycles = repo.list_training_cycles_by_trainer(current.id, limit=limit)
        if athlete_id is not None:
            cycles = [c for c in cycles if c["athlete_id"] == athlete_id]
        return [CycleResponse(**c) for c in cycles]
    if athlete_id is None:
        raise HTTPException(status_code=400, detail="athlete_id is required")
    try:
        require_manage_athlete(current, athlete_id)
    except PermissionDenied as e:
        raise HTTPException(status_code=403, detail=str(e))
    cycles = repo.list_training_cycles_by_athlete(athlete_id, limit=limit)
    return [CycleResponse(**c) for c in cycles]

@app.get("/cycles/{cycle_id}", response_model=CycleResponse, tags=["Cycles"])
def get_cycle(cycle_id: int = Path(..., ge=1)):
    current = get_current_user()
    cycle = repo.get_training_cycle(cycle_id)
    if not cycle:
        raise HTTPException(status_code=404, detail="Cycle not found")
    try:
        require_manage_cycle(current, cycle["athlete_id"], cycle["trainer_id"])
    except PermissionDenied as e:
        raise HTTPException(status_code=403, detail=str(e))
    return CycleResponse(**cycle)

@app.post("/cycles/{cycle_id}/targets", response_model=TargetResponse, tags=["Cycles"])
def create_target(cycle_id: int = Path(..., ge=1), data: TargetCreate = Body(...)):
    current = get_current_user()
    cycle = repo.get_training_cycle(cycle_id)
    if not cycle:
        raise HTTPException(status_code=404, detail="Cycle not found")
    try:
        require_manage_cycle(current, cycle["athlete_id"], cycle["trainer_id"])
    except PermissionDenied as e:
        raise HTTPException(status_code=403, detail=str(e))
    if current.role == "athlete":
        raise HTTPException(status_code=403, detail="Athletes cannot create targets")
    try:
        row = repo.create_training_target(cycle_id, data.exercise_id, data.target_weight, data.target_reps, data.target_sets, data.recommendation)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    return TargetResponse(**row)

@app.get("/cycles/{cycle_id}/targets", response_model=list[TargetResponse], tags=["Cycles"])
def list_targets(cycle_id: int = Path(..., ge=1)):
    current = get_current_user()
    cycle = repo.get_training_cycle(cycle_id)
    if not cycle:
        raise HTTPException(status_code=404, detail="Cycle not found")
    try:
        require_manage_cycle(current, cycle["athlete_id"], cycle["trainer_id"])
    except PermissionDenied as e:
        raise HTTPException(status_code=403, detail=str(e))
    targets = repo.list_training_targets_by_cycle(cycle_id)
    return [TargetResponse(**t) for t in targets]

@app.get("/cycles/{cycle_id}/plan-vs-fact", response_model=list[PlanFactResponse], tags=["Cycles"])
def get_cycle_plan_vs_fact(cycle_id: int = Path(..., ge=1)):
    current = get_current_user()
    cycle = repo.get_training_cycle(cycle_id)
    if not cycle:
        raise HTTPException(status_code=404, detail="Cycle not found")
    try:
        require_manage_cycle(current, cycle["athlete_id"], cycle["trainer_id"])
    except PermissionDenied as e:
        raise HTTPException(status_code=403, detail=str(e))
    rows = repo.get_cycle_plan_vs_fact(cycle_id)
    result = []
    for row in rows:
        if row["fact_max_weight"] is not None and row["target_weight"]:
            row["weight_progress_pct"] = round(float(row["fact_max_weight"]) / float(row["target_weight"]) * 100, 2)
        else:
            row["weight_progress_pct"] = None
        result.append(PlanFactResponse(**row))
    return result

# ==================== ЭНДПОЙНТЫ: ЗДОРОВЬЕ ====================

@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "ok", "service": "gym-tracker"}


def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema
    schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
    )
    schema.setdefault("components", {}).setdefault("securitySchemes", {})["BearerAuth"] = {
        "type": "http",
        "scheme": "bearer",
        "bearerFormat": "JWT",
    }
    for path, operations in schema.get("paths", {}).items():
        if path in {"/health", "/auth/login"}:
            continue
        for operation in operations.values():
            operation["security"] = [{"BearerAuth": []}]
    app.openapi_schema = schema
    return app.openapi_schema


app.openapi = custom_openapi

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
