import os
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

BASE_DIR = os.path.dirname(os.path.dirname(__file__))

# In production (Render), DATABASE_URL env var points to PostgreSQL.
# In local development, fall back to SQLite.
DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    f"sqlite:///{os.path.join(BASE_DIR, 'data', 'aula_rag.db')}"
)

# Render provides postgres:// but SQLAlchemy 1.4+ requires postgresql+psycopg2://
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+psycopg2://", 1)
elif DATABASE_URL.startswith("postgresql://") and "+psycopg2" not in DATABASE_URL:
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg2://", 1)

IS_SQLITE = DATABASE_URL.startswith("sqlite")

# Persistent storage directory (e.g. Render Disk /var/lib/aulateoria_data)
STORAGE_DIR = os.environ.get("STORAGE_DIR", "").strip()
UPLOADS_DIR = (
    os.path.join(STORAGE_DIR, "uploads")
    if STORAGE_DIR
    else os.path.join(BASE_DIR, "static", "uploads")
)
os.makedirs(UPLOADS_DIR, exist_ok=True)

# SQLite needs check_same_thread=False; PostgreSQL benefits from pool_pre_ping=True
if IS_SQLITE:
    engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
else:
    engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def run_migrations():
    """Automatically adds missing columns to SQLite / PostgreSQL tables if they don't exist."""
    from sqlalchemy import text
    with engine.connect() as conn:
        try:
            # Check existing columns in explanations table
            if DATABASE_URL.startswith("sqlite"):
                cursor = conn.execute(text("PRAGMA table_info(explanations)"))
                columns = [row[1] for row in cursor.fetchall()]
            else:
                cursor = conn.execute(text("SELECT column_name FROM information_schema.columns WHERE table_name='explanations'"))
                columns = [row[0] for row in cursor.fetchall()]

            bool_default = "BOOLEAN DEFAULT 1" if IS_SQLITE else "BOOLEAN DEFAULT TRUE"
            new_columns = [
                ("show_theory", bool_default),
                ("show_easier", bool_default),
                ("show_examples", bool_default),
            ]

            for col_name, col_type in new_columns:
                if col_name not in columns:
                    try:
                        conn.execute(text(f"ALTER TABLE explanations ADD COLUMN {col_name} {col_type}"))
                        conn.commit()
                        print(f"✅ Migration: Added column '{col_name}' to explanations table.")
                    except Exception as e:
                        print(f"⚠️ Migration column {col_name} notice: {e}")

            # Check existing columns in users table
            if DATABASE_URL.startswith("sqlite"):
                u_cursor = conn.execute(text("PRAGMA table_info(users)"))
                u_columns = [row[1] for row in u_cursor.fetchall()]
            else:
                u_cursor = conn.execute(text("SELECT column_name FROM information_schema.columns WHERE table_name='users'"))
                u_columns = [row[0] for row in u_cursor.fetchall()]

            if "google_id" not in u_columns:
                try:
                    conn.execute(text("ALTER TABLE users ADD COLUMN google_id VARCHAR"))
                    conn.commit()
                    print("✅ Migration: Added column 'google_id' to users table.")
                except Exception as e:
                    print(f"⚠️ Migration column google_id notice: {e}")
        except Exception as e:
            print(f"⚠️ Migration check error: {e}")

