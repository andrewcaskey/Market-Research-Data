from sqlalchemy import Integer, Text, TIMESTAMP
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func
from sqlalchemy.dialects.postgresql import ARRAY
from datetime import datetime
from typing import List, Optional
from app.database import Base


class ProblemHypothesis(Base):
    __tablename__ = "problem_hypotheses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    problem_type: Mapped[str] = mapped_column(Text, nullable=False)
    urgency: Mapped[str] = mapped_column(Text, nullable=False, server_default="medium")
    sector_tags: Mapped[Optional[List[str]]] = mapped_column(ARRAY(Text), nullable=True)
    target_icp: Mapped[Optional[str]] = mapped_column(Text)
    revenue_opportunity: Mapped[Optional[str]] = mapped_column(Text)
    action_recommendation: Mapped[Optional[str]] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default="active")
    source: Mapped[str] = mapped_column(Text, nullable=False, server_default="manual")
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), server_default=func.now())
