from datetime import datetime

from sqlalchemy import JSON, DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from ..db import Base


class ResumeFile(Base):
    __tablename__ = "resume_files"
    lang: Mapped[str] = mapped_column(String(2), primary_key=True)  # 'pt' | 'en'
    filename: Mapped[str] = mapped_column(String(255))
    stored_path: Mapped[str] = mapped_column(String(500))
    text: Mapped[str] = mapped_column(Text, default="")
    text_method: Mapped[str] = mapped_column(String(30), default="")  # pypdf | gemini_pdf | docx | texto
    uploaded_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class ProfileRecord(Base):
    """Perfil revisado e salvo por você (linha única, id=1). É o único usado no cálculo da nota."""

    __tablename__ = "profile"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    data: Mapped[dict] = mapped_column(JSON)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class ProfileExtractionRecord(Base):
    """Última extração feita pelo LLM a partir dos currículos (rascunho, nunca usado direto na nota)."""

    __tablename__ = "profile_extraction"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    data: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
