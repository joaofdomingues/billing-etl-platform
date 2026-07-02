import uuid
from datetime import datetime

from sqlalchemy import Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from billing_etl.infrastructure.database.base import Base, TimestampMixin


class ETLMetricRunModel(Base, TimestampMixin):
    __tablename__ = "etl_metric_runs"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    dag_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    pipeline_name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="success")
    records_processed: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
