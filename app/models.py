from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from .database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    name = Column(String, nullable=False)
    grade = Column(Integer, nullable=True, default=1)
    hashed_password = Column(String, nullable=True)
    google_id = Column(String, unique=True, index=True, nullable=True)
    is_admin = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_seen_at = Column(DateTime, default=datetime.utcnow)


class Explanation(Base):
    """A pedagogical explanation linked to a topic or question."""
    __tablename__ = "explanations"

    id = Column(Integer, primary_key=True, index=True)

    # --- Classification ---
    identifier  = Column(String, unique=True, index=True, nullable=True)   # e.g. EMAT1N0001
    subject     = Column(String, nullable=False, index=True)
    grade       = Column(Integer, nullable=True, index=True)
    bloque      = Column(String, nullable=True, index=True)
    contenido   = Column(String, nullable=True, index=True)
    dificultad  = Column(String, nullable=True, default="normal")          # basica | normal | avanzada

    # --- Content ---
    text         = Column(Text, nullable=False)                            # Main explanation text
    steps        = Column(Text, nullable=True)                             # JSON: ["Paso 1…", "Paso 2…"]
    easier_version = Column(Text, nullable=True)                           # Simpler alternative explanation
    examples     = Column(Text, nullable=True)                             # JSON: ["Ejemplo 1…", "Ejemplo 2…"]

    # --- Media ---
    audio_url   = Column(String, nullable=True)
    video_url   = Column(String, nullable=True)
    visual_url  = Column(String, nullable=True)
    easier_visual_url  = Column(String, nullable=True)
    examples_visual_url = Column(String, nullable=True)

    # --- Metadata & Visibility ---
    show_theory = Column(Boolean, default=True)                            # Show theory in blackboard/chat
    show_easier = Column(Boolean, default=True)                            # Show easier version button in blackboard/chat
    show_examples = Column(Boolean, default=True)                          # Show examples button in blackboard/chat
    source      = Column(String, nullable=True, default="manual")          # manual | ia_pdf | ia_csv
    is_active   = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    created_by  = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at  = Column(DateTime, default=datetime.utcnow)
    updated_at  = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    creator = relationship("User", foreign_keys=[created_by])


class UserProgress(Base):
    __tablename__ = "user_progress"

    id = Column(Integer, primary_key=True, index=True)
    user_id  = Column(Integer, index=True, nullable=False)
    subject  = Column(String, index=True, nullable=False)
    grade    = Column(Integer, nullable=True)
    bloque   = Column(String, nullable=True)
    contenido = Column(String, nullable=True)
    attempts = Column(Integer, default=0)
    successes = Column(Integer, default=0)
    last_attempt = Column(DateTime, default=datetime.utcnow)


class TopicExplanation(Base):
    """Legacy table kept for backwards compatibility."""
    __tablename__ = "topic_explanations"

    id = Column(Integer, primary_key=True, index=True)
    subject     = Column(String, nullable=False, index=True)
    grade       = Column(Integer, nullable=True)
    bloque      = Column(String, nullable=True)
    contenido   = Column(String, nullable=True, index=True)
    explanation = Column(Text, nullable=False)
    created_at  = Column(DateTime, default=datetime.utcnow)
    updated_at  = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class CachedExplanation(Base):
    """Semantic cache for generated RAG explanations to save API tokens and respond in 0 ms."""
    __tablename__ = "cached_explanations"

    id = Column(Integer, primary_key=True, index=True)
    cache_key = Column(String, unique=True, index=True, nullable=False)
    subject = Column(String, index=True, nullable=False)
    course_level = Column(String, nullable=True)
    bloque = Column(String, nullable=True)
    contenido = Column(String, nullable=True)
    prompt_query = Column(Text, nullable=False)
    explanation_response = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class License(Base):
    """Licencia de acceso a AulaRAG generada por el administrador."""
    __tablename__ = "licencias"

    id = Column(Integer, primary_key=True, index=True)
    codigo = Column(String(20), unique=True, index=True, nullable=False)
    tipo = Column(String(20), default="individual", nullable=False)  # individual | reutilizable
    nota = Column(String(255), nullable=True)
    estado = Column(String(20), default="activa", nullable=False)  # activa | revocada
    creada_en = Column(DateTime, default=datetime.utcnow)

    activaciones = relationship(
        "LicenseActivation",
        back_populates="licencia",
        cascade="all, delete-orphan",
        order_by="LicenseActivation.fecha_inicio.desc()",
    )


class LicenseActivation(Base):
    """Registro de activación de una licencia por un alumno."""
    __tablename__ = "licencia_activaciones"

    id = Column(Integer, primary_key=True, index=True)
    licencia_id = Column(Integer, ForeignKey("licencias.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    user_email = Column(String(255), nullable=False)
    estado = Column(String(20), default="activa", nullable=False)  # activa | revocada
    fecha_inicio = Column(DateTime, nullable=False)
    fecha_caducidad = Column(DateTime, nullable=False)
    creada_en = Column(DateTime, default=datetime.utcnow)

    licencia = relationship("License", back_populates="activaciones")

