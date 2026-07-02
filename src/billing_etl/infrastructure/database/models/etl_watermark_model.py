from datetime import datetime

from sqlalchemy import DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from billing_etl.infrastructure.database.base import Base


class ETLWatermarkModel(Base):
    __tablename__ = "etl_watermarks"

    pipeline_name: Mapped[str] = mapped_column(String(128), primary_key=True)
    last_processed_at: Mapped[datetime] = mapped_column(DateTime(timezone=False), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=False), nullable=False)
