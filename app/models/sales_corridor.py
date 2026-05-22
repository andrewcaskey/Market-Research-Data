from sqlalchemy import Integer, String, ARRAY
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class SalesCorridor(Base):
    __tablename__ = "sales_corridors"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    corridor_name: Mapped[str] = mapped_column(String(200), nullable=False)
    dominant_sectors: Mapped[list[str] | None] = mapped_column(ARRAY(String))
    competitive_intensity: Mapped[str | None] = mapped_column(String(100))
    entry_tactics: Mapped[str | None] = mapped_column(String(500))
    notes: Mapped[str | None] = mapped_column(String(500))

    anchor_employers = relationship("AnchorEmployer", back_populates="corridor")
