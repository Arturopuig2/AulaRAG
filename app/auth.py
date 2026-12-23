import hashlib
import os
from datetime import datetime, timedelta
from typing import Optional

from fastapi import Depends, HTTPException, Request, Response, status
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from . import models
from .database import get_db

DEFAULT_SECRET_KEY = "aula-rag-secret-change-me-in-production"
ENVIRONMENT = os.environ.get("ENVIRONMENT", "development").strip().lower()
IS_PRODUCTION = ENVIRONMENT == "production"
SECRET_KEY = os.environ.get("SECRET_KEY", DEFAULT_SECRET_KEY).strip()
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_DAYS = 30


def validate_production_security() -> None:
    """Impide arrancar en producción con una SECRET_KEY por defecto o demasiado corta."""
    if IS_PRODUCTION and (not SECRET_KEY or SECRET_KEY == DEFAULT_SECRET_KEY or len(SECRET_KEY) < 32):
        raise RuntimeError(
            "SECRET_KEY de desarrollo o insegura detectada en producción. "
            "Define una variable de entorno SECRET_KEY aleatoria de al menos 32 caracteres."
        )

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto", bcrypt__rounds=12)


def password_fingerprint(hashed_password: Optional[str]) -> str:
    """Huella corta del hash actual para invalidar tokens al cambiar la contraseña."""
    return hashlib.sha256((hashed_password or "").encode("utf-8")).hexdigest()[:16]


def set_auth_cookie(response: Response, token: str) -> None:
    """Establece la cookie HttpOnly de sesión (con Secure en producción HTTPS)."""
    response.set_cookie(
        key="access_token",
        value=token,
        max_age=60 * 60 * 24 * ACCESS_TOKEN_EXPIRE_DAYS,
        path="/",
        httponly=True,
        secure=IS_PRODUCTION,
        samesite="lax",
    )


def clear_auth_cookie(response: Response) -> None:
    """Elimina la cookie de sesión."""
    response.delete_cookie(
        key="access_token",
        path="/",
        httponly=True,
        secure=IS_PRODUCTION,
        samesite="lax",
    )


def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(days=ACCESS_TOKEN_EXPIRE_DAYS))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def _get_token_from_request(request: Request) -> Optional[str]:
    """Extract JWT from cookie or Authorization header."""
    token = request.cookies.get("access_token")
    if not token:
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            token = auth_header.split(" ", 1)[1]
    return token


async def get_current_user(request: Request, db: Session = Depends(get_db)) -> models.User:
    token = _get_token_from_request(request)
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="No autenticado",
    )
    if not token:
        raise credentials_exception
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    user = db.query(models.User).filter(models.User.email == email).first()
    if user is None:
        raise credentials_exception
    if "pwd_fp" in payload and payload.get("pwd_fp") != password_fingerprint(user.hashed_password):
        raise credentials_exception
    return user


async def get_current_user_optional(request: Request, db: Session = Depends(get_db)) -> Optional[models.User]:
    """Returns the current user or None (for pages that work with or without auth)."""
    try:
        return await get_current_user(request, db)
    except HTTPException:
        return None


def get_user_license_info(user: models.User, db: Session) -> dict:
    """Calcula el estado de licencia vigente para un usuario (modelo AulaCorrector)."""
    if user.is_admin:
        return {
            "licencia_activa": True,
            "licencia_estado": "admin",
            "licencia_codigo": None,
            "licencia_fecha_inicio": None,
            "licencia_fecha_caducidad": None,
        }

    ahora = datetime.utcnow()
    activaciones = (
        db.query(models.LicenseActivation)
        .join(models.License, models.LicenseActivation.licencia_id == models.License.id)
        .filter(models.LicenseActivation.user_id == user.id)
        .order_by(models.LicenseActivation.fecha_caducidad.desc())
        .all()
    )

    if not activaciones:
        return {
            "licencia_activa": False,
            "licencia_estado": "sin_licencia",
            "licencia_codigo": None,
            "licencia_fecha_inicio": None,
            "licencia_fecha_caducidad": None,
        }

    vigentes = [
        act
        for act in activaciones
        if act.estado == "activa"
        and act.licencia
        and act.licencia.estado == "activa"
        and act.fecha_caducidad > ahora
    ]
    if vigentes:
        principal = vigentes[0]
        fecha_inicio_min = min(a.fecha_inicio for a in vigentes)
        return {
            "licencia_activa": True,
            "licencia_estado": "activa",
            "licencia_codigo": principal.licencia.codigo,
            "licencia_fecha_inicio": fecha_inicio_min.isoformat() if fecha_inicio_min else None,
            "licencia_fecha_caducidad": principal.fecha_caducidad.isoformat() if principal.fecha_caducidad else None,
        }

    reciente = activaciones[0]
    estado = "revocada"
    if reciente.estado == "activa" and reciente.licencia and reciente.licencia.estado == "activa":
        estado = "caducada"

    return {
        "licencia_activa": False,
        "licencia_estado": estado,
        "licencia_codigo": reciente.licencia.codigo if reciente.licencia else None,
        "licencia_fecha_inicio": reciente.fecha_inicio.isoformat() if reciente.fecha_inicio else None,
        "licencia_fecha_caducidad": reciente.fecha_caducidad.isoformat() if reciente.fecha_caducidad else None,
    }


def calcular_nueva_caducidad(db: Session, user: models.User, ahora: datetime) -> datetime:
    """Calcula la nueva fecha de caducidad sumando 365 días a la validez vigente o desde hoy."""
    estado = get_user_license_info(user, db)
    cad_str = estado.get("licencia_fecha_caducidad")
    if estado.get("licencia_activa") and cad_str:
        cad_actual = datetime.fromisoformat(cad_str)
        if cad_actual > ahora:
            return cad_actual + timedelta(days=365)
    return ahora + timedelta(days=365)


def require_active_license(user: models.User, db: Session) -> dict:
    """Raises 403 if the non-admin user does not have an active, non-expired license."""
    info = get_user_license_info(user, db)
    if not info["licencia_activa"]:
        raise HTTPException(
            status_code=403,
            detail=f"license_{info['licencia_estado']}",
        )
    return info
