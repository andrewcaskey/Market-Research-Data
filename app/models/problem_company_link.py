from sqlalchemy import Integer, Text, TIMESTAMP, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func
from datetime import datetime
from typing import Optional
from app.database import Base


class ProblemCompanyLink(Base):
    __tablename__ = "problem_company_links"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    problem_id: Mapped[int] = mapped_column(Integer, ForeignKey("problem_hypotheses.id", ondelete="CASCADE"), nullable=False)
    company_id: Mapped[int] = mapped_column(Integer, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    relevance_note: Mapped[Optional[str]] = mapped_column(Text)
    research_status: Mapped[str] = mapped_column(Text, nullable=False, server_default="watching")
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), server_default=func.now())
