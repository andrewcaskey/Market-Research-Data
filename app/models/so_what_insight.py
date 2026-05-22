from sqlalchemy import Integer, String, ForeignKey, Enum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base
import enum


class InsightCategory(str, enum.Enum):
    targeting = "targeting"
    timing = "timing"
    risk = "risk"


class SoWhatInsight(Base):
    __tablename__ = "so_what_insights"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    geo_layer_id: Mapped[int] = mapped_column(Integer, ForeignKey("geographic_layers.id"), nullable=False)
    insight_text: Mapped[str] = mapped_column(String(1000), nullable=False)
    category: Mapped[InsightCategory] = mapped_column(Enum(InsightCategory), nullable=False)

    geo_layer = relationship("GeographicLayer", back_populates="so_what_insights")
