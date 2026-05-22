from sqlalchemy import Integer, String, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class AnchorEmployer(Base):
    __tablename__ = "anchor_employers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    employer_name: Mapped[str] = mapped_column(String(200), nullable=False)
    industry: Mapped[str | None] = mapped_column(String(200))
    corridor_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("sales_corridors.id"))
    notes: Mapped[str | None] = mapped_column(String(500))

    corridor = relationship("SalesCorridor", back_populates="anchor_employers")
