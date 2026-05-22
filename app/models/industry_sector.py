from sqlalchemy import Integer, String, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class IndustrySector(Base):
    __tablename__ = "industry_sectors"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    geo_layer_id: Mapped[int] = mapped_column(Integer, ForeignKey("geographic_layers.id"), nullable=False)
    sector_name: Mapped[str] = mapped_column(String(200), nullable=False)
    market_size: Mapped[str | None] = mapped_column(String(200))
    market_size_unit: Mapped[str | None] = mapped_column(String(50))
    growth_rate: Mapped[str | None] = mapped_column(String(100))
    growth_rate_period: Mapped[str | None] = mapped_column(String(50))
    trend_1: Mapped[str | None] = mapped_column(String(300))
    trend_2: Mapped[str | None] = mapped_column(String(300))
    trend_3: Mapped[str | None] = mapped_column(String(300))
    source_notes: Mapped[str | None] = mapped_column(String(500))

    geo_layer = relationship("GeographicLayer", back_populates="industry_sectors")
