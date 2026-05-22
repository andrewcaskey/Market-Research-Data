from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class GeographicLayer(Base):
    __tablename__ = "geographic_layers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    description: Mapped[str | None] = mapped_column(String(500))

    macro_metrics = relationship("MacroMetric", back_populates="geo_layer")
    industry_sectors = relationship("IndustrySector", back_populates="geo_layer")
    market_dynamics = relationship("MarketDynamic", back_populates="geo_layer")
    so_what_insights = relationship("SoWhatInsight", back_populates="geo_layer")
