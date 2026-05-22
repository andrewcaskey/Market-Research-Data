from sqlalchemy import Integer, Text, Date, TIMESTAMP
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func
from datetime import date, datetime
from app.database import Base


class IntelligenceBrief(Base):
    __tablename__ = "intelligence_briefs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    brief_date: Mapped[date] = mapped_column(Date, nullable=False, unique=True)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    executive_summary: Mapped[str] = mapped_column(Text, nullable=False)
    top_opportunities: Mapped[dict] = mapped_column(JSONB, nullable=False)
    macro_summary: Mapped[str] = mapped_column(Text, nullable=False)
    sector_highlights: Mapped[dict] = mapped_column(JSONB, nullable=False)
    risks_to_watch: Mapped[str] = mapped_column(Text, nullable=False)
    model_used: Mapped[str] = mapped_column(Text, nullable=False)
    tokens_used: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), server_default=func.now())
