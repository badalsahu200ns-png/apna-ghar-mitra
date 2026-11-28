from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.security import (
    create_access_token,
    get_current_user,
    get_optional_auth_user,
    hash_password,
    require_roles,
    verify_password,
)
from app.database.seed import seed_database
from app.database.session import get_db
from app.models.entities import LearningModule, LearningProgress, Notification, User, now_ist
from app.schemas.schemas import (
    AdminSetupRequest,
    AuthConfigResponse,
    HealthResponse,
    LearningModuleOut,
    LearningProgressSubmit,
    LoginRequest,
    LoginResponse,
    NotificationOut,
    RegisterRequest,
    SalesTargetOut,
    SalesTargetUpdate,
    UserProfileOut,
    UserProfileUpdate,
)
from app.services import analytics_service
from app.utils.formatters import today_ist

router = APIRouter()


@router.get("/auth/config", response_model=AuthConfigResponse, tags=["Auth"])
def api_auth_config(db: Session = Depends(get_db)):
    admin_count = db.query(User).filter(User.role == "admin").count()
    has_admin = admin_count > 0
    user_count = db.query(User).count()
    return AuthConfigResponse(
        auth_required=settings.auth_enforced,
        demo_mode=not settings.is_production,
        app_env=settings.APP_ENV,
        allow_registration=(not settings.is_production) or user_count == 0,
        has_admin=has_admin,
        needs_setup=not has_admin,
    )


@router.post("/auth/login", response_model=LoginResponse, tags=["Auth"])
def api_login(payload: LoginRequest, db: Session = Depends(get_db)):
    identifier = payload.username.strip()
    user = db.query(User).filter(or_(User.username == identifier, User.email == identifier)).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid username or password")
    token = create_access_token(user.username, user.id, role=user.role)
    return LoginResponse(
        access_token=token,
        expires_in=settings.ACCESS_TOKEN_TTL_SECONDS,
        username=user.username,
        full_name=user.full_name,
        role=user.role,
        is_demo=user.is_demo,
    )


@router.post("/auth/setup-admin", response_model=LoginResponse, status_code=status.HTTP_201_CREATED, tags=["Auth"])
def api_setup_admin(payload: AdminSetupRequest, db: Session = Depends(get_db)):
    existing_admin = db.query(User).filter(User.role == "admin").first()
    if existing_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator account already exists. First-time setup is disabled.",
        )
    username = payload.username.strip()
    email = payload.email.strip() if payload.email else None
    if db.query(User).filter(User.username == username).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username is already taken.")
    if email and db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email is already registered.")

    admin = User(
        username=username,
        email=email,
        full_name=payload.full_name.strip(),
        business_name=payload.business_name.strip(),
        hashed_password=hash_password(payload.password),
        role="admin",
        is_demo=False,
    )
    db.add(admin)
    db.commit()
    db.refresh(admin)
    token = create_access_token(admin.username, admin.id, role=admin.role)
    return LoginResponse(
        access_token=token,
        expires_in=settings.ACCESS_TOKEN_TTL_SECONDS,
        username=admin.username,
        full_name=admin.full_name,
        role=admin.role,
        is_demo=admin.is_demo,
    )


@router.post("/auth/register", response_model=LoginResponse, status_code=status.HTTP_201_CREATED, tags=["Auth"])
def api_register(payload: RegisterRequest, db: Session = Depends(get_db)):
    user_count = db.query(User).count()
    if settings.is_production and user_count > 0:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Self-registration is disabled in production once an initial account exists.",
        )
    username = payload.username.strip()
    email = payload.email.strip() if payload.email else None
    if db.query(User).filter(User.username == username).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username is already taken.")
    if email and db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email is already registered.")

    assigned_role = "admin" if user_count == 0 else ("consultant" if settings.is_production else payload.role)
    user = User(
        username=username,
        email=email,
        full_name=payload.full_name.strip(),
        business_name=payload.business_name.strip(),
        hashed_password=hash_password(payload.password),
        role=assigned_role,
        is_demo=False,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    token = create_access_token(user.username, user.id, role=user.role)
    return LoginResponse(
        access_token=token,
        expires_in=settings.ACCESS_TOKEN_TTL_SECONDS,
        username=user.username,
        full_name=user.full_name,
        role=user.role,
        is_demo=user.is_demo,
    )


@router.post("/auth/demo-session", response_model=LoginResponse, tags=["Auth"])
def api_demo_session(db: Session = Depends(get_db)):
    """Development/demo-only passwordless session issuer (strictly blocked in production)."""
    if settings.is_production:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Demo session sign-in is disabled in production.",
        )
    user = db.query(User).filter(User.is_demo.is_(True)).first() or db.query(User).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Demo user profile not initialized.")
    token = create_access_token(user.username, user.id, role=user.role)
    return LoginResponse(
        access_token=token,
        expires_in=settings.ACCESS_TOKEN_TTL_SECONDS,
        username=user.username,
        full_name=user.full_name,
        role=user.role,
        is_demo=user.is_demo,
    )


@router.get("/auth/me", response_model=UserProfileOut, tags=["Auth"])
def api_auth_me(current_user: User = Depends(get_current_user)):
    return current_user


# --- Health ---
@router.get("/health", response_model=HealthResponse, tags=["System"])
def api_health(db: Session = Depends(get_db)):
    db_ok = False
    try:
        db.query(User).first()
        db_ok = True
    except Exception:
        db_ok = False
    return HealthResponse(
        status="ok" if db_ok else "degraded",
        app_name=settings.APP_NAME,
        environment=settings.APP_ENV,
        timezone=settings.TIMEZONE,
        database_connected=db_ok,
        timestamp=today_ist().isoformat(),
    )


# --- Dashboard & Reports ---
@router.get("/dashboard/summary", tags=["Dashboard"])
def api_dashboard_summary(
    start_date: Optional[str] = Query(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$"),
    end_date: Optional[str] = Query(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$"),
    consultant: Optional[str] = None,
    locality: Optional[str] = None,
    stage: Optional[str] = None,
    db: Session = Depends(get_db),
    _auth_user=Depends(get_optional_auth_user),
):
    return analytics_service.get_dashboard_summary(db, start_date, end_date, consultant, locality, stage)


@router.get("/dashboard/analytics", tags=["Dashboard"])
def api_dashboard_analytics(
    period: str = "all",
    start_date: Optional[str] = Query(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$"),
    end_date: Optional[str] = Query(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$"),
    db: Session = Depends(get_db),
    _auth_user=Depends(get_optional_auth_user),
):
    return analytics_service.get_sales_analytics(db, period, start_date, end_date)


@router.get("/reports/sales", tags=["Reports"])
def api_reports_sales(
    period: str = "all",
    start_date: Optional[str] = Query(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$"),
    end_date: Optional[str] = Query(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$"),
    db: Session = Depends(get_db),
    _auth_user=Depends(get_optional_auth_user),
):
    return analytics_service.get_sales_analytics(db, period, start_date, end_date)


@router.get("/reports/conversions", tags=["Reports"])
def api_reports_conversions(
    period: str = "all",
    start_date: Optional[str] = Query(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$"),
    end_date: Optional[str] = Query(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$"),
    db: Session = Depends(get_db),
    _auth_user=Depends(get_optional_auth_user),
):
    data = analytics_service.get_sales_analytics(db, period, start_date, end_date)
    return {
        "kpis": data["kpis"],
        "conversion_funnel": data["conversion_funnel"],
        "lead_sources": data["lead_sources"],
    }


@router.get("/reports/targets", tags=["Reports"])
def api_reports_targets(db: Session = Depends(get_db), _auth_user=Depends(get_optional_auth_user)):
    return analytics_service.get_targets(db)


@router.get("/reports/consultants", tags=["Reports"])
def api_reports_consultants(db: Session = Depends(get_db), _auth_user=Depends(get_optional_auth_user)):
    return analytics_service.get_consultant_performance(db)


@router.put("/reports/targets", response_model=SalesTargetOut, tags=["Reports"])
def api_update_target(payload: SalesTargetUpdate, db: Session = Depends(get_db), _auth_user=Depends(get_optional_auth_user)):
    return analytics_service.upsert_target(db, payload)


# --- Notifications ---
@router.get("/notifications", response_model=List[NotificationOut], tags=["Notifications"])
def api_list_notifications(db: Session = Depends(get_db), _auth_user=Depends(get_optional_auth_user)):
    return db.query(Notification).order_by(Notification.created_at.desc()).limit(25).all()


@router.put("/notifications/{notification_id}/read", response_model=NotificationOut, tags=["Notifications"])
def api_mark_notification_read(notification_id: int, db: Session = Depends(get_db), _auth_user=Depends(get_optional_auth_user)):
    notif = db.query(Notification).filter(Notification.id == notification_id).first()
    if not notif:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found")
    notif.is_read = True
    db.commit()
    db.refresh(notif)
    return notif


@router.put("/notifications/read-all", tags=["Notifications"])
def api_mark_all_notifications_read(db: Session = Depends(get_db), _auth_user=Depends(get_optional_auth_user)):
    db.query(Notification).update({Notification.is_read: True})
    db.commit()
    return {"status": "ok"}


# --- Academy ---
@router.get("/academy/modules", response_model=List[LearningModuleOut], tags=["Academy"])
def api_list_academy_modules(
    category: Optional[str] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
    _auth_user=Depends(get_optional_auth_user),
):
    user = db.query(User).first()
    progress_map = {}
    if user:
        for p in db.query(LearningProgress).filter(LearningProgress.user_id == user.id).all():
            progress_map[p.module_id] = p

    q = db.query(LearningModule)
    if category and category != "All":
        q = q.filter(LearningModule.category == category)
    if search:
        term = f"%{search.strip()}%"
        q = q.filter(LearningModule.title.ilike(term) | LearningModule.summary.ilike(term))
    modules = q.order_by(LearningModule.sort_order.asc()).all()

    result = []
    for m in modules:
        prog = progress_map.get(m.id)
        result.append(
            LearningModuleOut(
                id=m.id,
                slug=m.slug,
                title=m.title,
                category=m.category,
                summary=m.summary,
                content_markdown=m.content_markdown,
                practical_example=m.practical_example,
                conversation_script=m.conversation_script,
                quiz_question=m.quiz_question,
                quiz_options=m.quiz_options,
                quiz_correct_index=m.quiz_correct_index,
                quiz_explanation=m.quiz_explanation,
                disclaimer=m.disclaimer,
                sort_order=m.sort_order,
                completed=prog.completed if prog else False,
                quiz_score=prog.quiz_score if prog else None,
            )
        )
    return result


@router.get("/academy/modules/{module_id}", response_model=LearningModuleOut, tags=["Academy"])
def api_get_academy_module(module_id: int, db: Session = Depends(get_db), _auth_user=Depends(get_optional_auth_user)):
    m = db.query(LearningModule).filter(LearningModule.id == module_id).first()
    if not m:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Learning module not found")
    user = db.query(User).first()
    prog = None
    if user:
        prog = (
            db.query(LearningProgress)
            .filter(LearningProgress.user_id == user.id, LearningProgress.module_id == m.id)
            .first()
        )
    return LearningModuleOut(
        id=m.id,
        slug=m.slug,
        title=m.title,
        category=m.category,
        summary=m.summary,
        content_markdown=m.content_markdown,
        practical_example=m.practical_example,
        conversation_script=m.conversation_script,
        quiz_question=m.quiz_question,
        quiz_options=m.quiz_options,
        quiz_correct_index=m.quiz_correct_index,
        quiz_explanation=m.quiz_explanation,
        disclaimer=m.disclaimer,
        sort_order=m.sort_order,
        completed=prog.completed if prog else False,
        quiz_score=prog.quiz_score if prog else None,
    )


@router.post("/academy/progress", tags=["Academy"])
def api_submit_academy_progress(payload: LearningProgressSubmit, db: Session = Depends(get_db), _auth_user=Depends(get_optional_auth_user)):
    user = db.query(User).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User profile not found")
    m = db.query(LearningModule).filter(LearningModule.id == payload.module_id).first()
    if not m:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Learning module not found")

    is_correct = None
    score = None
    if payload.selected_option_index is not None:
        is_correct = payload.selected_option_index == m.quiz_correct_index
        score = 100 if is_correct else 0

    prog = (
        db.query(LearningProgress)
        .filter(LearningProgress.user_id == user.id, LearningProgress.module_id == m.id)
        .first()
    )
    if prog:
        prog.completed = payload.mark_completed or prog.completed
        if score is not None:
            prog.quiz_score = score
        if prog.completed and not prog.completed_at:
            prog.completed_at = now_ist()
        prog.updated_at = now_ist()
    else:
        prog = LearningProgress(
            user_id=user.id,
            module_id=m.id,
            completed=payload.mark_completed,
            quiz_score=score,
            completed_at=now_ist() if payload.mark_completed else None,
        )
        db.add(prog)
    db.commit()
    return {
        "module_id": m.id,
        "completed": prog.completed,
        "quiz_score": prog.quiz_score,
        "is_correct": is_correct,
        "explanation": m.quiz_explanation,
    }


# --- Settings & Demo Data Management ---
@router.get("/settings/profile", response_model=UserProfileOut, tags=["Settings"])
def api_get_profile(db: Session = Depends(get_db), auth_user=Depends(get_optional_auth_user)):
    user = db.query(User).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User profile not found")
    out = UserProfileOut.model_validate(user)
    if auth_user is None and not user.is_demo:
        from app.core.security import mask_email, mask_phone
        out.phone = mask_phone(out.phone) if out.phone else None
        out.email = mask_email(out.email) if out.email else None
    return out


@router.put("/settings/profile", response_model=UserProfileOut, tags=["Settings"])
def api_update_profile(payload: UserProfileUpdate, db: Session = Depends(get_db), _auth_user=Depends(get_optional_auth_user)):
    user = db.query(User).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User profile not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(user, k, v)
    user.updated_at = now_ist()
    db.commit()
    db.refresh(user)
    return user


@router.post("/settings/reset-demo", tags=["Settings"])
def api_reset_demo_data(db: Session = Depends(get_db), _admin_user=Depends(require_roles("admin"))):
    if settings.APP_ENV not in ("development", "test"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Demo data reset is only allowed in development or test environments.",
        )
    result = seed_database(db, force_reset=True)
    return {"status": "reset_complete", **result}
