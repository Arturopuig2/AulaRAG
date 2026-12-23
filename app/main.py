# Main FastAPI application for AulaRAG - Updated AgenteLengua rules to mandate concrete examples inside Explicación y Reglas
from contextlib import asynccontextmanager
import json
import os
import re

from fastapi import Depends, FastAPI, Form, HTTPException, Request, UploadFile, File, BackgroundTasks
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, StreamingResponse
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware
from authlib.integrations.starlette_client import OAuth
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload
from datetime import datetime, timedelta, timezone
from typing import Optional, List

from .rag_engine import get_gemini_response, get_gemini_response_stream, upload_new_file_to_gemini
from . import models
from .auth import (
    ENVIRONMENT,
    IS_PRODUCTION,
    SECRET_KEY,
    ALGORITHM,
    validate_production_security,
    password_fingerprint,
    set_auth_cookie,
    clear_auth_cookie,
    get_current_user,
    get_password_hash,
    verify_password,
    create_access_token,
    get_user_license_info,
    calcular_nueva_caducidad,
    require_active_license,
    ACCESS_TOKEN_EXPIRE_DAYS,
)
from .database import STORAGE_DIR, UPLOADS_DIR, engine, get_db, run_migrations
from .rate_limit import (
    limit_auth_login,
    limit_auth_register,
    limit_auth_forgot,
    limit_license_activate,
    limit_ai_requests,
)
from .security import sanitize_input_text, audit_child_safety_and_pii
from .multi_agent_system import router


@asynccontextmanager
async def lifespan(_: FastAPI):
    validate_production_security()
    models.Base.metadata.create_all(bind=engine)
    run_migrations()
    yield


app = FastAPI(
    title="Aula Teoría AI Assistant",
    lifespan=lifespan,
    docs_url=None if IS_PRODUCTION else "/docs",
    redoc_url=None if IS_PRODUCTION else "/redoc",
    openapi_url=None if IS_PRODUCTION else "/openapi.json",
)
app.add_middleware(SessionMiddleware, secret_key=SECRET_KEY)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    if IS_PRODUCTION:
        response.headers.setdefault(
            "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
        )
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
            "font-src 'self' https://fonts.gstatic.com data:; "
            "img-src 'self' data: blob: https:; "
            "media-src 'self' data: blob:; "
            "connect-src 'self'; "
            "frame-ancestors 'none'; "
            "base-uri 'self'; "
            "form-action 'self' https://accounts.google.com",
        )
    return response

GOOGLE_CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID", "").strip()
GOOGLE_CLIENT_SECRET = os.environ.get("GOOGLE_CLIENT_SECRET", "").strip()

oauth = OAuth()
if GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET:
    oauth.register(
        name="google",
        client_id=GOOGLE_CLIENT_ID,
        client_secret=GOOGLE_CLIENT_SECRET,
        server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
        client_kwargs={"scope": "openid email profile"},
    )

# Admin status update for explanations
@app.post("/admin-status-update")
async def global_status_update(request: Request, db: Session = Depends(get_db)):
    try:
        user = await get_current_user(request, db)
        if not user or not user.is_admin:
            return JSONResponse({"error": "No autorizado"}, status_code=403)
        data = await request.json()
        eid = data.get("id")
        new_status = data.get("is_active")
        exp = db.query(models.Explanation).filter(models.Explanation.id == eid).first()
        if not exp:
            return JSONResponse({"error": "No encontrado"}, status_code=404)
        exp.is_active = bool(new_status)
        db.commit()
        return {"ok": True, "id": eid, "active": exp.is_active}
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

# Mount static files and templates (mount persistent uploads first when STORAGE_DIR is configured)
if STORAGE_DIR:
    app.mount("/static/uploads", StaticFiles(directory=UPLOADS_DIR), name="uploads")
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

@app.middleware("http")
async def add_no_cache_header(request: Request, call_next):
    response = await call_next(request)
    if request.url.path.startswith("/static/") or request.url.path == "/":
        response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
    return response

# ── Admin router ──────────────────────────────────────────────────────────────
from .routers.admin import router as admin_router  # noqa: E402
app.include_router(admin_router)


# ── Admin Dependency ──────────────────────────────────────────────────────────

async def check_admin(user: models.User = Depends(get_current_user)):
    if not user.is_admin:
        raise HTTPException(status_code=403, detail="Acceso denegado: Se requieren permisos de administrador")
    return user


# ── Healthcheck ───────────────────────────────────────────────────────────────

@app.get("/api/health")
def health_check():
    return {"status": "ok", "app": "AULA TEORIA"}


# ── Auth pages ────────────────────────────────────────────────────────────────

@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    return templates.TemplateResponse(request=request, name="login.html")

@app.get("/register", response_class=HTMLResponse)
async def register_page(request: Request):
    return templates.TemplateResponse(request=request, name="register.html")

@app.get("/privacidad", response_class=HTMLResponse)
async def privacy_page(request: Request):
    return templates.TemplateResponse(request=request, name="privacidad.html")

@app.get("/terminos", response_class=HTMLResponse)
async def terms_page(request: Request):
    return templates.TemplateResponse(request=request, name="terminos.html")


# ── Auth API ──────────────────────────────────────────────────────────────────

@app.post("/auth/register", dependencies=[Depends(limit_auth_register)])
async def register(
    request: Request,
    db: Session = Depends(get_db),
):
    data = await request.json()
    name = data.get("name", "").strip()
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")
    accept_terms = bool(data.get("accept_terms", False))

    # Validate
    if not accept_terms:
        raise HTTPException(
            status_code=400,
            detail="Debes aceptar la Política de Privacidad, las Condiciones de Uso y confirmar la autorización de padre/madre/tutor legal",
        )
    if not name:
        raise HTTPException(status_code=400, detail="El nombre es obligatorio")
    email_regex = r'^[^\s@]+@[^\s@]+\.[^\s@]+$'
    if not re.match(email_regex, email):
        raise HTTPException(status_code=400, detail="El correo electrónico no es válido")
    if len(password) < 8 or not re.search(r'[A-Za-z]', password) or not re.search(r'\d', password):
        raise HTTPException(status_code=400, detail="La contraseña debe tener al menos 8 caracteres, una letra y un número")

    # Check uniqueness
    if db.query(models.User).filter(models.User.email == email).first():
        raise HTTPException(status_code=400, detail="Este correo ya está registrado")

    user = models.User(
        email=email,
        name=name,
        hashed_password=get_password_hash(password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"id": user.id, "email": user.email, "name": user.name}


@app.post("/auth/token", dependencies=[Depends(limit_auth_login)])
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    email = form_data.username.strip().lower()
    user = db.query(models.User).filter(models.User.email == email).first()
    if not user or not user.hashed_password or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Correo o contraseña incorrectos")

    token = create_access_token(
        data={"sub": user.email, "pwd_fp": password_fingerprint(user.hashed_password)},
        expires_delta=timedelta(days=ACCESS_TOKEN_EXPIRE_DAYS),
    )
    response = JSONResponse({"access_token": token, "token_type": "bearer"})
    set_auth_cookie(response, token)
    return response


@app.post("/auth/logout")
async def logout():
    response = JSONResponse({"ok": True})
    clear_auth_cookie(response)
    return response


@app.get("/auth/google")
async def login_google(request: Request):
    if not (GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET):
        return RedirectResponse(url="/login?google_error=not_configured", status_code=302)
    redirect_uri = str(request.url_for("auth_google_callback"))
    if "127.0.0.1" not in str(request.url) and "localhost" not in str(request.url):
        redirect_uri = redirect_uri.replace("http://", "https://")
    return await oauth.google.authorize_redirect(request, redirect_uri)


@app.get("/auth/google/callback", name="auth_google_callback")
async def auth_google_callback(request: Request, db: Session = Depends(get_db)):
    if not (GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET):
        return RedirectResponse(url="/login?google_error=not_configured", status_code=302)

    try:
        token_data = await oauth.google.authorize_access_token(request)
        user_info = token_data.get("userinfo")
        if not user_info:
            user_info = await oauth.google.userinfo(token=token_data)
    except Exception as e:
        print(f"[GOOGLE_AUTH_ERROR] {e}")
        return RedirectResponse(url="/login?google_error=oauth_failed", status_code=302)

    email = (user_info.get("email") or "").strip().lower()
    google_id = user_info.get("sub")
    name = (user_info.get("name") or "").strip() or email.split("@")[0]

    if not email:
        return RedirectResponse(url="/login?google_error=no_email", status_code=302)

    user = db.query(models.User).filter(
        (models.User.google_id == google_id) | (models.User.email == email)
    ).first()
    if not user:
        user = models.User(
            email=email,
            name=name,
            google_id=google_id,
            hashed_password=None,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    elif not user.google_id and google_id:
        user.google_id = google_id
        db.commit()
        db.refresh(user)

    access_token = create_access_token(
        data={"sub": user.email, "pwd_fp": password_fingerprint(user.hashed_password)},
        expires_delta=timedelta(days=ACCESS_TOKEN_EXPIRE_DAYS),
    )
    response = RedirectResponse(url="/", status_code=302)
    set_auth_cookie(response, access_token)
    return response


@app.post("/auth/forgot-password", dependencies=[Depends(limit_auth_forgot)])
async def forgot_password(request: Request, db: Session = Depends(get_db)):
    import smtplib
    from email.mime.multipart import MIMEMultipart
    from email.mime.text import MIMEText

    data = await request.json()
    email_clean = (data.get("email") or "").strip().lower()
    user = db.query(models.User).filter(models.User.email == email_clean).first()
    if not user:
        return {
            "message": "Si el correo electrónico está registrado, recibirás un enlace para restablecer tu contraseña."
        }

    reset_token = create_access_token(
        {"sub": str(user.id), "type": "reset"},
        expires_delta=timedelta(minutes=15),
    )
    base_url = str(request.base_url).rstrip("/")
    if "127.0.0.1" not in base_url and "localhost" not in base_url:
        base_url = base_url.replace("http://", "https://")
    reset_link = f"{base_url}/login?reset_token={reset_token}"

    smtp_host = os.getenv("SMTP_HOST")
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_user = os.getenv("SMTP_USER")
    smtp_pass = os.getenv("SMTP_PASSWORD")

    if not all([smtp_host, smtp_user, smtp_pass]):
        print("==================================================")
        print(f"PASSWORD RESET LINK FOR {user.email}:")
        print(reset_link)
        print("==================================================")
        return {
            "message": "Si el correo electrónico está registrado, recibirás un enlace para restablecer tu contraseña."
        }

    try:
        msg = MIMEMultipart()
        msg["From"] = smtp_user
        msg["To"] = user.email
        msg["Subject"] = "Recuperar contraseña - AulaRAG"
        body = (
            f"Hola {user.name},\n\n"
            f"Aquí tienes tu enlace para restablecer tu contraseña en AulaRAG:\n\n"
            f"{reset_link}\n\n"
            "Este enlace caducará en 15 minutos."
        )
        msg.attach(MIMEText(body, "plain"))

        server = smtplib.SMTP(smtp_host, smtp_port)
        server.starttls()
        server.login(smtp_user, smtp_pass)
        server.send_message(msg)
        server.quit()
        return {"message": "Te hemos enviado un enlace para restablecer tu contraseña a tu correo electrónico."}
    except Exception as exc:
        print(f"Error sending password reset email: {exc}")
        raise HTTPException(status_code=500, detail="Error al enviar el correo de recuperación.")


@app.post("/auth/reset-password", dependencies=[Depends(limit_auth_forgot)])
async def reset_password(request: Request, db: Session = Depends(get_db)):
    from jose import JWTError, jwt

    data = await request.json()
    token = (data.get("token") or "").strip()
    new_password = data.get("new_password") or ""

    if len(new_password) < 8 or not re.search(r'[A-Za-z]', new_password) or not re.search(r'\d', new_password):
        raise HTTPException(
            status_code=400,
            detail="La contraseña debe tener al menos 8 caracteres, una letra y un número",
        )

    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        if payload.get("type") != "reset":
            raise HTTPException(status_code=400, detail="Token de recuperación inválido.")
        user_id = int(payload.get("sub"))
    except (JWTError, TypeError, ValueError):
        raise HTTPException(status_code=400, detail="El enlace de recuperación es inválido o ha caducado.")

    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado.")

    user.hashed_password = get_password_hash(new_password)
    db.commit()
    return {"message": "Contraseña restablecida correctamente. Ya puedes iniciar sesión."}


@app.get("/auth/me")
async def me(current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    user_grade = getattr(current_user, "grade", 1) or 1
    license_info = get_user_license_info(current_user, db)
    return {
        "id": current_user.id,
        "email": current_user.email,
        "name": current_user.name,
        "grade": user_grade,
        "is_admin": current_user.is_admin,
        "has_password": bool(current_user.hashed_password),
        **license_info,
    }


@app.post("/auth/activate-license", dependencies=[Depends(limit_license_activate)])
async def activate_license(request: Request, db: Session = Depends(get_db)):
    try:
        current_user = await get_current_user(request, db)
    except HTTPException:
        return JSONResponse({"error": "not_authenticated"}, status_code=401)

    data = await request.json()
    raw_code = (data.get("codigo") or data.get("code") or "").strip().upper().replace("-", "").replace(" ", "")
    if not raw_code:
        return JSONResponse({"error": "Introduce un código de licencia válido."}, status_code=400)

    lic = (
        db.query(models.License)
        .options(joinedload(models.License.activaciones))
        .filter(models.License.codigo == raw_code)
        .first()
    )
    if not lic:
        return JSONResponse({"error": "El código de licencia no existe."}, status_code=404)

    if lic.estado == "revocada":
        return JSONResponse({"error": "Esta licencia ha sido revocada por el administrador."}, status_code=400)

    if lic.tipo == "individual":
        if lic.activaciones:
            return JSONResponse({"error": "Esta licencia ya ha sido activada."}, status_code=400)
    else:
        ya_usada_por_mi = any(act.user_id == current_user.id for act in lic.activaciones)
        if ya_usada_por_mi:
            return JSONResponse({"error": "Ya has activado este código reutilizable anteriormente."}, status_code=400)

    ahora = datetime.utcnow()
    nueva_caducidad = calcular_nueva_caducidad(db, current_user, ahora)

    activacion = models.LicenseActivation(
        licencia_id=lic.id,
        user_id=current_user.id,
        user_email=current_user.email,
        estado="activa",
        fecha_inicio=ahora,
        fecha_caducidad=nueva_caducidad,
    )
    db.add(activacion)
    db.commit()

    return {"ok": True, "license": get_user_license_info(current_user, db)}


@app.post("/auth/profile")
async def update_profile(
    request: Request,
    name: str = Form(...),
    grade: int = Form(...),
    email: Optional[str] = Form(None),
    current_password: Optional[str] = Form(None),
    new_password: Optional[str] = Form(None),
    db: Session = Depends(get_db)
):
    try:
        current_user = await get_current_user(request, db)
    except HTTPException:
        return JSONResponse({"error": "not_authenticated"}, status_code=401)

    clean_name = name.strip()
    if not clean_name:
        return JSONResponse({"error": "El nombre no puede estar vacío"}, status_code=400)

    if grade not in [1, 2, 3, 4, 5, 6]:
        grade = 1

    clean_email = (email or current_user.email or "").strip().lower()
    email_changed = bool(clean_email) and clean_email != current_user.email
    password_changed = bool(new_password)

    # Si cambia correo o contraseña y el usuario ya tiene contraseña, exigir contraseña actual
    if (email_changed or password_changed) and current_user.hashed_password:
        if not current_password or not verify_password(current_password, current_user.hashed_password):
            return JSONResponse({"error": "La contraseña actual no es correcta"}, status_code=400)

    if email_changed:
        email_regex = r'^[^\s@]+@[^\s@]+\.[^\s@]+$'
        if not re.match(email_regex, clean_email):
            return JSONResponse({"error": "El correo electrónico no es válido"}, status_code=400)
        existing = (
            db.query(models.User)
            .filter(models.User.email == clean_email, models.User.id != current_user.id)
            .first()
        )
        if existing:
            return JSONResponse({"error": "Este correo electrónico ya está en uso"}, status_code=400)
        current_user.email = clean_email
        db.query(models.LicenseActivation).filter(
            models.LicenseActivation.user_id == current_user.id
        ).update({"user_email": clean_email})

    if password_changed:
        if len(new_password) < 8 or not re.search(r'[A-Za-z]', new_password) or not re.search(r'\d', new_password):
            return JSONResponse(
                {"error": "La nueva contraseña debe tener al menos 8 caracteres, una letra y un número"},
                status_code=400,
            )
        current_user.hashed_password = get_password_hash(new_password)

    current_user.name = clean_name
    current_user.grade = grade
    db.commit()
    db.refresh(current_user)

    license_info = get_user_license_info(current_user, db)
    payload = {
        "ok": True,
        "user": {
            "id": current_user.id,
            "email": current_user.email,
            "name": current_user.name,
            "grade": current_user.grade,
            "is_admin": current_user.is_admin,
            "has_password": bool(current_user.hashed_password),
            **license_info,
        }
    }
    response = JSONResponse(payload)
    # Reemitir cookie JWT si cambió correo o contraseña para mantener la sesión activa
    if email_changed or password_changed:
        new_token = create_access_token(
            data={"sub": current_user.email, "pwd_fp": password_fingerprint(current_user.hashed_password)},
            expires_delta=timedelta(days=ACCESS_TOKEN_EXPIRE_DAYS),
        )
        set_auth_cookie(response, new_token)
    return response


@app.delete("/auth/me")
async def delete_me(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Derecho de supresión (RGPD): elimina la cuenta y anonimiza sus activaciones de licencia."""
    if current_user.is_admin:
        otros_admins = (
            db.query(models.User)
            .filter(models.User.is_admin.is_(True), models.User.id != current_user.id)
            .count()
        )
        if otros_admins == 0:
            raise HTTPException(
                status_code=400,
                detail="No puedes eliminar la única cuenta de Administrador.",
            )

    db.query(models.LicenseActivation).filter(
        models.LicenseActivation.user_id == current_user.id
    ).update(
        {"user_id": None, "user_email": "usuario-eliminado@anonimizado"},
        synchronize_session=False,
    )
    db.query(models.UserProgress).filter(
        models.UserProgress.user_id == current_user.id
    ).delete(synchronize_session=False)
    db.query(models.Explanation).filter(
        models.Explanation.created_by == current_user.id
    ).update({"created_by": None}, synchronize_session=False)

    db.delete(current_user)
    db.commit()

    response = JSONResponse({"ok": True})
    clear_auth_cookie(response)
    return response


# ── Main app page ─────────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    return templates.TemplateResponse(request=request, name="index.html")


# ── Temario API ───────────────────────────────────────────────────────────────

@app.get("/api/temario/{subject}")
async def get_temario(subject: str):
    """Generic endpoint to serve the syllabus JSON for any subject."""
    SUBJECT_FILES = {
        "lengua":              "lengua/temario_lengua.json",
        "matematicas":         "matematicas/temario_matematicas.txt",
        "valenciano":          "valenciano/temario_valenciano.json",
        "ingles":              "ingles/temario_ingles.json",
    }

    relative_path = SUBJECT_FILES.get(subject.lower())
    if not relative_path:
        raise HTTPException(status_code=404, detail=f"Temario not found for subject: '{subject}'")

    base_data_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "source_files")
    file_path = os.path.join(base_data_dir, relative_path)
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return JSONResponse(content=data)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"Temario file not found: {relative_path}")
    except Exception as e:
        return JSONResponse(content={"error": str(e)}, status_code=500)


# ── Admin Panel ────────────────────────────────────────────────────────────────

@app.get("/admin/exercises", response_class=HTMLResponse)
async def admin_page(request: Request, user: models.User = Depends(check_admin)):
    return templates.TemplateResponse(request=request, name="admin.html", context={"user": user})


# Admin CRUD handled in routers/admin.py


# Logic moved to top of file

@app.post("/chat", dependencies=[Depends(limit_ai_requests)])
async def chat_endpoint(
    request: Request,
    message: str = Form(...),
    subject: str = Form("general"),
    course_level: str = Form(""),
    bloque: str = Form(""),
    contenido: str = Form(""),
    reset_history: bool = Form(False),
    exercise_num: int = Form(0),
    db: Session = Depends(get_db),
):
    # Require authentication
    try:
        current_user = await get_current_user(request, db)
    except HTTPException:
        return JSONResponse({"error": "not_authenticated"}, status_code=401)

    require_active_license(current_user, db)

    # Update last_seen_at
    current_user.last_seen_at = datetime.now(timezone.utc)
    db.commit()

    # Security Audit & Sanitization via AgenteSeguridad
    is_safe, message = router.security_agent.audit_input(message)
    if not is_safe:
        return JSONResponse({"response": message, "is_correct": False}, status_code=400)

    try:
        stats_query = db.query(models.UserProgress).filter(
            models.UserProgress.user_id == current_user.id
        )
        if subject != "general":
            stats_query = stats_query.filter(func.lower(models.UserProgress.subject) == subject.lower())
        
        raw_stats = stats_query.all()
        mastery_stats = []
        for s in raw_stats:
            rate = (s.successes / s.attempts) if s.attempts > 0 else 0
            mastery_stats.append({
                "subject": s.subject,
                "bloque": s.bloque,
                "contenido": s.contenido,
                "attempts": s.attempts,
                "successes": s.successes,
                "rate": round(rate * 100, 1)
            })
        mastery_stats.sort(key=lambda x: x["rate"])
        
        response_text, is_correct, media_info = await get_gemini_response(
            message, subject, course_level, str(current_user.email), 
            reset_history, 
            mastery_stats=mastery_stats[:10],
            bloque=bloque,
            contenido=contenido
        )
        return JSONResponse({
            "response": response_text,
            "is_correct": is_correct,
            "visual_url": media_info.get("visual_url"),
            "audio_url": media_info.get("audio_url")
        })
    except Exception as e:
        print(f"Error in chat_endpoint: {e}")
        return JSONResponse(
            {"error": str(e)},
            status_code=500
        )

@app.post("/chat/stream", dependencies=[Depends(limit_ai_requests)])
async def chat_stream_endpoint(
    request: Request,
    message: str = Form(...),
    subject: str = Form("general"),
    course_level: str = Form(""),
    bloque: str = Form(""),
    contenido: str = Form(""),
    reset_history: bool = Form(False),
    db: Session = Depends(get_db),
):
    try:
        current_user = await get_current_user(request, db)
    except HTTPException:
        return JSONResponse({"error": "not_authenticated"}, status_code=401)

    require_active_license(current_user, db)

    current_user.last_seen_at = datetime.now(timezone.utc)
    db.commit()

    return StreamingResponse(
        get_gemini_response_stream(
            user_message=message,
            subject=subject,
            course_level=course_level,
            user_id=str(current_user.email),
            reset_history=reset_history,
            bloque=bloque,
            contenido=contenido,
            db_session=db
        ),
        media_type="text/event-stream"
    )


# ── Upload (admin) ────────────────────────────────────────────────────────────

@app.post("/upload")
async def upload_file(
    request: Request,
    file: UploadFile = File(...),
    subject: str = Form("general"),
    db: Session = Depends(get_db),
):
    current_user = await get_current_user(request, db)
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Not authorized")

    import shutil
    if not file.filename.endswith(".pdf"):
        return {"error": "Only PDF files are supported"}

    source_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "source_files", subject)
    os.makedirs(source_dir, exist_ok=True)
    file_path = os.path.join(source_dir, file.filename)

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    success = upload_new_file_to_gemini(file_path, subject)
    if success:
        return {"filename": file.filename, "status": "Successfully uploaded and indexed by Gemini"}
    else:
        return {"error": "Failed to index file in Gemini API"}


# ── Theory Explanations ───────────────────────────────────────────────────────

@app.get("/explanations/get")
async def get_explanation(
    request: Request,
    subject: str,
    grade: int,
    bloque: str = "",
    contenido: str = "",
    db: Session = Depends(get_db),
):
    """Returns the verified explanation for the given filters."""
    try:
        current_user = await get_current_user(request, db)
    except HTTPException:
        return JSONResponse({"error": "not_authenticated"}, status_code=401)

    require_active_license(current_user, db)

    from app.rag_engine import get_db_explanation_obj
    exp = get_db_explanation_obj(subject=subject, grade=grade, bloque=bloque, contenido=contenido)
    if not exp:
        return JSONResponse({"error": "not_found"}, status_code=404)

    return {
        "id": exp.id,
        "content": exp.text,
        "easier_version": exp.easier_version or "",
        "examples": exp.examples or "",
        "visual_url": exp.visual_url or "",
        "easier_visual_url": exp.easier_visual_url or "",
        "examples_visual_url": exp.examples_visual_url or "",
        "audio_url": exp.audio_url or "",
        "video_url": exp.video_url or "",
        "show_theory": True if getattr(exp, "show_theory", True) is None else getattr(exp, "show_theory", True),
        "show_easier": True if getattr(exp, "show_easier", True) is None else getattr(exp, "show_easier", True),
        "show_examples": True if getattr(exp, "show_examples", True) is None else getattr(exp, "show_examples", True),
        "is_verified": bool(getattr(exp, "is_verified", False)),
    }


@app.get("/stats/mastery")
async def get_user_mastery(
    request: Request,
    subject: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """Returns a summary of topics where the user struggles (success rate < 70%)."""
    try:
        current_user = await get_current_user(request, db)
    except HTTPException:
        return JSONResponse({"error": "not_authenticated"}, status_code=401)

    require_active_license(current_user, db)

    q = db.query(models.UserProgress).filter(models.UserProgress.user_id == current_user.id)
    if subject:
        q = q.filter(func.lower(models.UserProgress.subject) == subject.lower())
    
    # Get all progress records
    progress_records = q.all()
    
    # Sort by success rate to find weaknesses
    stats = []
    for p in progress_records:
        rate = (p.successes / p.attempts) if p.attempts > 0 else 0
        stats.append({
            "subject": p.subject,
            "grade": p.grade,
            "bloque": p.bloque,
            "contenido": p.contenido,
            "attempts": p.attempts,
            "successes": p.successes,
            "rate": round(rate * 100, 1)
        })
    
    # Sort by rate (worst first)
    stats.sort(key=lambda x: x["rate"])
    
    return {"stats": stats[:5]} # Return top 5 weaknesses


# Admin Bank actions handled in routers/admin.py


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
