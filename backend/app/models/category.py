from sqlalchemy.orm import relationship, Mapped, mapped_column
from sqlalchemy import String

from app.core.database import Base



class Category(Base):
    __tablename__ = "categories"

    id:Mapped[int] = mapped_column(primary_key=True)
    name:Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    slug:Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)

    products: Mapped[list["Product"]] = relationship(back_populates="category")
