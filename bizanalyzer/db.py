"""Thread + message storage with SQLAlchemy (SQLite locally, MySQL in production)."""
import os
import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Thread(Base):
    __tablename__ = "threads"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    title: Mapped[str] = mapped_column(String(200))
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    messages: Mapped[list["Msg"]] = relationship(back_populates="thread", cascade="all, delete-orphan", order_by="Msg.id")


class Msg(Base):
    __tablename__ = "messages"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    thread_id: Mapped[str] = mapped_column(ForeignKey("threads.id"))
    role: Mapped[str] = mapped_column(String(20))
    content: Mapped[str] = mapped_column(Text)
    thread: Mapped[Thread] = relationship(back_populates="messages")


engine = create_engine(os.getenv("DATABASE_URL", "sqlite:///bizanalyzer.db"))
Base.metadata.create_all(engine)


def list_threads():
    with Session(engine) as s:
        return [(t.id, t.title) for t in s.scalars(select(Thread).order_by(Thread.updated_at.desc()))]


def create_thread(first_prompt: str) -> str:
    title = " ".join(first_prompt.split())[:60] or "New idea"
    with Session(engine) as s:
        t = Thread(title=title)
        s.add(t)
        s.commit()
        return t.id


def get_messages(thread_id: str) -> list[dict]:
    with Session(engine) as s:
        t = s.get(Thread, thread_id)
        return [{"role": m.role, "content": m.content} for m in t.messages] if t else []


def add_message(thread_id: str, role: str, content: str):
    with Session(engine) as s:
        t = s.get(Thread, thread_id)
        if not t:
            return
        t.messages.append(Msg(role=role, content=content))
        t.updated_at = datetime.utcnow()
        s.commit()


def delete_thread(thread_id: str):
    with Session(engine) as s:
        t = s.get(Thread, thread_id)
        if t:
            s.delete(t)
            s.commit()
