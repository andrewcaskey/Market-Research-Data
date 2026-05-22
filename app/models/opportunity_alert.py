from sqlalchemy import Integer, BigInteger, Text, Boolean, Date, TIMESTAMP, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func
from datetime import date, datetime
from app.database import Base


class OpportunityAlert(Base):
    __tablename__ = "opportunity_alerts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    alert_type: Mapped[str] = mapped_column(Text, nullable=False)
    urgency: Mapped[str] = mapped_column(Text, nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    action_recommendation: Mapped[str] = mapped_column(Text, nullable=False)
    sector_tag: Mapped[str | None] = mapped_column(Text)
    geo_tag: Mapped[str | None] = mapped_column(Text)
    related_insight_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("ai_insights.id"))
    related_signal_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("market_signals.id"))
    is_dismissed: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    dismissed_at: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True))
    valid_until: Mapped[date | None] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), server_default=func.now())
