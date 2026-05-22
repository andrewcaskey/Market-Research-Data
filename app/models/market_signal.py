from sqlalchemy import BigInteger, Text, Numeric, Date, TIMESTAMP
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.sql import func
from datetime import date, datetime
from decimal import Decimal
from app.database import Base


class MarketSignal(Base):
    __tablename__ = "market_signals"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    source: Mapped[str] = mapped_column(Text, nullable=False)
    signal_type: Mapped[str] = mapped_column(Text, nullable=False)
    series_id: Mapped[str | None] = mapped_column(Text)
    sector_tag: Mapped[str | None] = mapped_column(Text)
    geo_tag: Mapped[str | None] = mapped_column(Text)
    title: Mapped[str | None] = mapped_column(Text)
    raw_value: Mapped[Decimal | None] = mapped_column(Numeric)
    text_content: Mapped[str | None] = mapped_column(Text)
    source_url: Mapped[str | None] = mapped_column(Text)
    observation_date: Mapped[date] = mapped_column(Date, nullable=False)
    fetched_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), server_default=func.now())
    metadata_json: Mapped[dict | None] = mapped_column(JSONB)
