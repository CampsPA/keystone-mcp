# This file conatins a one-row table that replaces the .qp_tokens.json file
# The newest refresh token now lives in the database where my PC, the container and later Railway can all reach

from app.database import Base
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime
from sqlalchemy.sql import func
from sqlalchemy import DateTime

# The newest QuickBooks refresh token, 1 row with id = 1

class QbToken(Base):
    __tablename__ = "qb_tokens"
    id : Mapped[int] = mapped_column(primary_key=True, index= True)
    refresh_token : Mapped[str] = mapped_column()
    create_at : Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

