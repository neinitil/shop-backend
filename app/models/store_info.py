from sqlalchemy import String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class StoreInfo(Base):
    __tablename__ = "store_info"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    address: Mapped[str] = mapped_column(String(300), nullable=False)
    phone: Mapped[str] = mapped_column(String(50), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    telegram_url: Mapped[str | None] = mapped_column(String(255), nullable=True)
    working_hours: Mapped[str] = mapped_column(String(150), nullable=False)
    about: Mapped[str | None] = mapped_column(Text, nullable=True)
