from datetime import date, datetime
from sqlalchemy import DateTime, ForeignKey, func
from sqlalchemy.orm import relationship, Mapped, mapped_column
from app.database import Base
from typing import Optional

# created_at : Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now()) - 
# records the day, time the record was saved in  UTC (Eastern Time) - only use this when a record is saved

# No need to use index=True for the id's since Postgresql does it automatically

class Schedule(Base):
    __tablename__ = "schedule"

    id : Mapped[int] = mapped_column(primary_key=True)
    job_name : Mapped[str] = mapped_column(unique=True)
    status : Mapped[str] = mapped_column()
    install_start : Mapped[date | None] = mapped_column()
    install_complete : Mapped[date | None] = mapped_column()
    crew : Mapped[str | None ] = mapped_column()
    created_at : Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    deliveries = relationship("Delivery", back_populates="schedule")
    inspections = relationship("Inspection", back_populates="schedule")
    warranty_claims = relationship("WarrantyClaim", back_populates="schedule")




class Delivery(Base):
    __tablename__ = "deliveries"

    id : Mapped[int] = mapped_column(primary_key=True)
    job_name : Mapped[str] = mapped_column(ForeignKey("schedule.job_name"))
    po_number : Mapped[str] = mapped_column(ForeignKey("po_tracking.po_number"))
    item_name : Mapped[str] = mapped_column()
    qty : Mapped[int] = mapped_column()
    delivered_date : Mapped[date] = mapped_column()
    ticket : Mapped[str | None] = mapped_column()
    created_at : Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    # Relationships 
    schedule = relationship("Schedule", back_populates="deliveries")
    po_tracking = relationship("PoTracking", back_populates="deliveries")


class Inspection(Base):
    __tablename__ = "inspections"

    id : Mapped[int] = mapped_column(primary_key=True)
    job_name : Mapped[str] = mapped_column(ForeignKey("schedule.job_name"))
    item_name : Mapped[str] = mapped_column()
    qty_found :Mapped[int] = mapped_column()
    inspected_date : Mapped[date] = mapped_column()
    notes : Mapped[Optional[str]] = mapped_column()
    created_at : Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    schedule = relationship("Schedule", back_populates="inspections")


class WarrantyClaim(Base):
    __tablename__ = "warranty_claims"

    id : Mapped[int] = mapped_column(primary_key=True)
    job_name : Mapped[str] = mapped_column(ForeignKey("schedule.job_name"))
    opened_date : Mapped[date] = mapped_column()
    issue : Mapped[str] = mapped_column()
    cause : Mapped[str | None] = mapped_column()
    status : Mapped[str] = mapped_column()
    created_at : Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    schedule = relationship("Schedule", back_populates="warranty_claims")







