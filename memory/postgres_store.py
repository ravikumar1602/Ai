from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List

from loguru import logger

try:
    from sqlalchemy import JSON, Column, Integer, String, Text, create_engine, text
    from sqlalchemy.orm import declarative_base, sessionmaker
except Exception:
    create_engine = None
    declarative_base = None
    sessionmaker = None
    Column = Integer = String = Text = JSON = None
    text = None


Base = declarative_base() if declarative_base else object


if declarative_base:
    class MemoryEvent(Base):  # type: ignore[misc, valid-type]
        __tablename__ = "memory_events"
        id = Column(Integer, primary_key=True)
        user_id = Column(String(120), nullable=False)
        category = Column(String(120), nullable=False)
        content = Column(Text, nullable=False)
        metadata = Column(JSON, nullable=False)
else:
    class MemoryEvent:  # pragma: no cover
        pass


@dataclass(slots=True)
class PostgresStore:
    dsn: str

    def __post_init__(self) -> None:
        self.engine = None
        self.Session = None
        if create_engine is None:
            logger.warning("SQLAlchemy unavailable, PostgresStore disabled.")
            return
        try:
            self.engine = create_engine(self.dsn, pool_pre_ping=True)
            Base.metadata.create_all(self.engine)
            self.Session = sessionmaker(bind=self.engine)
        except Exception as exc:
            logger.warning(f"PostgresStore connection failed: {exc}")
            self.engine = None
            self.Session = None

    def healthy(self) -> bool:
        return self.engine is not None

    def insert(self, user_id: str, category: str, content: str, metadata: Dict[str, Any]) -> None:
        if self.Session is None:
            return
        session = self.Session()
        try:
            event = MemoryEvent(user_id=user_id, category=category, content=content, metadata=metadata)
            session.add(event)
            session.commit()
        except Exception as exc:
            session.rollback()
            logger.warning(f"Postgres insert failed: {exc}")
        finally:
            session.close()

    def query(self, user_id: str, keyword: str, limit: int = 20) -> List[Dict[str, Any]]:
        if self.Session is None:
            return []
        session = self.Session()
        try:
            rows = (
                session.query(MemoryEvent)
                .filter(MemoryEvent.user_id == user_id)  # type: ignore[attr-defined]
                .filter(MemoryEvent.content.ilike(f"%{keyword}%"))  # type: ignore[attr-defined]
                .order_by(MemoryEvent.id.desc())  # type: ignore[attr-defined]
                .limit(limit)
                .all()
            )
            return [
                {
                    "category": row.category,
                    "content": row.content,
                    "metadata": row.metadata,
                }
                for row in rows
            ]
        finally:
            session.close()
