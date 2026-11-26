"""MySQL persistence for CHARTA predictions.

Not part of the dissertation pipeline (Layers 1-5 are stateless, file-to-file
per §3.4) — this is a deployment-layer addition so the dashboard can show a
history of past predictions. Every write is best-effort: if MySQL is
unreachable, /predict and /predict/upload still work, they just skip the
history row and log a warning instead of failing the request.
"""
import logging
import os
from datetime import datetime, timezone

from sqlalchemy import JSON, Column, DateTime, Float, Integer, String, create_engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

logger = logging.getLogger(__name__)

# mysql+pymysql://user:password@host:3306/dbname — override via env var.
# Works with MySQL 8 and MariaDB 10.4+ (XAMPP). docker-compose.yml overrides
# the host to `mysql`; locally the default is localhost.
DATABASE_URL = os.environ.get(
    "DATABASE_URL", "mysql+pymysql://charta:charta@localhost:3306/charta"
)

engine = create_engine(DATABASE_URL, pool_pre_ping=True, pool_recycle=280)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    pass


class Prediction(Base):
    """One row per /predict or /predict/upload call that completed successfully."""

    __tablename__ = "predictions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    patient_id = Column(String(255), nullable=False, index=True)
    predicted_risk = Column(Float, nullable=False)
    risk_level = Column(String(16), nullable=False)
    top_entities = Column(JSON, nullable=True)
    summary = Column(String(2000), nullable=True)
    checkpoint_is_untrained_placeholder = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))


def init_db() -> bool:
    """Create tables if they don't exist. Returns False (and logs) if MySQL is unreachable."""
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("Connected to MySQL at %s — predictions table ready.", DATABASE_URL)
        return True
    except SQLAlchemyError as exc:
        logger.warning(
            "MySQL unavailable (%s) — prediction history will be disabled. "
            "/predict and /predict/upload still work.",
            exc,
        )
        return False


def save_prediction(report: dict) -> None:
    """Best-effort insert. Never raises — a DB outage must not break /predict."""
    session: Session = SessionLocal()
    try:
        row = Prediction(
            patient_id=str(report.get("patient_id", "")),
            predicted_risk=float(report.get("predicted_risk", 0.0)),
            risk_level=str(report.get("risk_level", "")),
            top_entities=report.get("top_entities"),
            summary=str(report.get("summary", ""))[:2000],
            checkpoint_is_untrained_placeholder=int(
                bool(report.get("_checkpoint_is_untrained_placeholder"))
            ),
        )
        session.add(row)
        session.commit()
    except SQLAlchemyError as exc:
        logger.warning("Could not save prediction to MySQL: %s", exc)
        session.rollback()
    finally:
        session.close()


def list_predictions(limit: int = 50) -> list[dict]:
    """Most recent predictions first. Raises SQLAlchemyError if MySQL is unreachable —
    the /predictions endpoint turns that into a 503 rather than a 500."""
    session: Session = SessionLocal()
    try:
        rows = (
            session.query(Prediction)
            .order_by(Prediction.id.desc())
            .limit(limit)
            .all()
        )
        return [
            {
                "id": r.id,
                "patient_id": r.patient_id,
                "predicted_risk": r.predicted_risk,
                "risk_level": r.risk_level,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in rows
        ]
    finally:
        session.close()
