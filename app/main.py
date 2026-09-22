# Main FastAPI application for AulaRAG - Updated AgenteLengua rules to mandate concrete examples inside Explicación y Reglas
import json
import os
import re

from fastapi import Depends, FastAPI, Form, HTTPException, Request, UploadFile, File, BackgroundTasks
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, StreamingResponse
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import func
from sqlalchemy.orm import Session
from datetime import datetime, timedelta, timezone
from typing import Optional, List

from .rag_engine import get_gemini_response, get_gemini_response_stream, upload_new_file_to_gemini
from . import models
from .auth import (
    get_current_user,
    get_password_hash,
    verify_password,
    create_access_token,
    ACCESS_TOKEN_EXPIRE_DAYS,
)
from .database import engine, get_db, run_migrations
from .security import sanitize_input_text, audit_child_safety_and_pii
from .multi_agent_system import router


# Create DB tables on startup & run migrations
models.Base.metadata.create_all(bind=engine)
run_migrations()

app = FastAPI(title="Aula RAG AI Assistant")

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

# Mount static files and templates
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


# ── Auth pages ────────────────────────────────────────────────────────────────

@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})

@app.get("/register", response_class=HTMLResponse)
async def register_page(request: Request):
    return templates.TemplateResponse("register.html", {"request": request})


# ── Auth API ──────────────────────────────────────────────────────────────────

@app.post("/auth/register")
async def register(
    request: Request,
    db: Session = Depends(get_db),
):
    data = await request.json()
    name = data.get("name", "").strip()
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    # Validate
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


@app.post("/auth/token")
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    email = form_data.username.strip().lower()
    user = db.query(models.User).filter(models.User.email == email).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Correo o contraseña incorrectos")

    token = create_access_token(
        data={"sub": user.email},
        expires_delta=timedelta(days=ACCESS_TOKEN_EXPIRE_DAYS),
    )
    return {"access_token": token, "token_type": "bearer"}


@app.post("/auth/logout")
async def logout():
    response = RedirectResponse(url="/login", status_code=302)
    response.delete_cookie("access_token")
    return response


@app.get("/auth/me")
async def me(current_user: models.User = Depends(get_current_user)):
    user_grade = getattr(current_user, "grade", 1) or 1
    return {
        "id": current_user.id,
        "email": current_user.email,
        "name": current_user.name,
        "grade": user_grade,
        "is_admin": current_user.is_admin
    }


@app.post("/auth/profile")
async def update_profile(
    request: Request,
    name: str = Form(...),
    grade: int = Form(...),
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

    current_user.name = clean_name
    current_user.grade = grade
    db.commit()
    db.refresh(current_user)

    return {
        "ok": True,
        "user": {
            "id": current_user.id,
            "email": current_user.email,
            "name": current_user.name,
            "grade": current_user.grade,
            "is_admin": current_user.is_admin
        }
    }


# ── Main app page ─────────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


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
    return templates.TemplateResponse("admin.html", {"request": request, "user": user})


# Admin CRUD handled in routers/admin.py


# Logic moved to top of file

@app.post("/chat")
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

@app.post("/chat/stream")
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
        await get_current_user(request, db)
    except HTTPException:
        return JSONResponse({"error": "not_authenticated"}, status_code=401)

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
