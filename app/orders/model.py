from datetime import date, datetime
from sqlalchemy import DateTime, ForeignKey, func
from sqlalchemy.orm import relationship, Mapped, mapped_column
from app.database import Base

class PoTracking(Base):
    __tablename__ = "po_tracking"

    id : Mapped[int] = mapped_column(primary_key=True)
    po_number : Mapped[str] = mapped_column(unique=True)
    expected_date : Mapped[date] = mapped_column()
    created_at : Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    receipts = relationship("Receipt", back_populates="po_tracking")
    deliveries = relationship("Delivery", back_populates="po_tracking")


class Receipt(Base):
    __tablename__ = "receipts"

    id : Mapped[int] = mapped_column(primary_key=True)
    po_number : Mapped[str] = mapped_column(ForeignKey("po_tracking.po_number"))
    item_name : Mapped[str] = mapped_column()
    qty : Mapped[int] = mapped_column()
    received_date : Mapped[date] = mapped_column()
    received_by : Mapped[str | None] = mapped_column()
    created_at : Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    po_tracking = relationship("PoTracking", back_populates="receipts")
