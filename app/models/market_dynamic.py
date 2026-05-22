from sqlalchemy import Integer, String, ForeignKey, Enum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base
import enum


class DynamicType(str, enum.Enum):
    growth = "growth"
    declining = "declining"
    risk = "risk"


class MarketDynamic(Base):
    __tablename__ = "market_dynamics"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    geo_layer_id: Mapped[int] = mapped_column(Integer, ForeignKey("geographic_layers.id"), nullable=False)
    type: Mapped[DynamicType] = mapped_column(Enum(DynamicType), nullable=False)
    description: Mapped[str] = mapped_column(String(500), nullable=False)
    time_horizon: Mapped[str | None] = mapped_column(String(50))

    geo_layer = relationship("GeographicLayer", back_populates="market_dynamics")
