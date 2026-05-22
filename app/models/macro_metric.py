from sqlalchemy import Integer, String, Boolean, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class MacroMetric(Base):
    __tablename__ = "macro_metrics"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    geo_layer_id: Mapped[int] = mapped_column(Integer, ForeignKey("geographic_layers.id"), nullable=False)
    metric_name: Mapped[str] = mapped_column(String(200), nullable=False)
    value: Mapped[str | None] = mapped_column(String(100))
    unit: Mapped[str | None] = mapped_column(String(100))
    year: Mapped[int | None] = mapped_column(Integer)
    source_url: Mapped[str | None] = mapped_column(String(500))
    is_dated: Mapped[bool] = mapped_column(Boolean, default=False)

    geo_layer = relationship("GeographicLayer", back_populates="macro_metrics")
