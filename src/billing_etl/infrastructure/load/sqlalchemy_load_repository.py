from __future__ import annotations

from collections.abc import Sequence
from typing import Any, TypeVar

from loguru import logger
from sqlalchemy import Table, delete, insert, select, text
from sqlalchemy.orm import Session

T = TypeVar("T")


class SQLAlchemyLoadRepository:
    """Generic SQLAlchemy load repository with bulk insert, upsert and transaction support."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def bulk_insert(self, model_cls: type[T], rows: Sequence[dict[str, Any]]) -> int:
        if not rows:
            return 0
        self._session.execute(insert(model_cls).values(list(rows)))
        self._session.flush()
        logger.info("Bulk insert completed", model=model_cls.__name__, rows=len(rows))
        return len(rows)

    def bulk_upsert(
        self,
        model_cls: type[T],
        rows: Sequence[dict[str, Any]],
        *,
        unique_key: str | None = None,
        conflict_columns: Sequence[str] | None = None,
    ) -> int:
        if not rows:
            return 0

        table = model_cls.__table__
        values = list(rows)
        if unique_key is not None:
            conflict_columns = [unique_key]
        if conflict_columns is None:
            conflict_columns = [column.name for column in table.primary_key.columns]
        if not conflict_columns:
            raise ValueError("No conflict columns available for upsert")

        dialect_name = self._session.bind.dialect.name if self._session.bind is not None else ""
        if dialect_name in {"mysql", "mysql+pymysql", "singlestore"}:
            for row in values:
                self._session.execute(self._build_mysql_upsert(table, row, conflict_columns), row)
        else:
            for row in values:
                self._session.execute(self._build_sqlite_upsert(table, row, conflict_columns), row)

        self._session.flush()
        logger.info(
            "Bulk upsert completed",
            model=model_cls.__name__,
            rows=len(rows),
            conflict_columns=list(conflict_columns or []),
        )
        return len(rows)

    def commit(self) -> None:
        self._session.commit()

    def rollback(self) -> None:
        self._session.rollback()

    def delete_existing(self, model_cls: type[T], *, where_clause: Any | None = None) -> int:
        stmt = delete(model_cls)
        if where_clause is not None:
            stmt = stmt.where(where_clause)
        result = self._session.execute(stmt)
        self._session.flush()
        return int(result.rowcount or 0)

    def exists(self, model_cls: type[T], *, where_clause: Any | None = None) -> bool:
        stmt = select(model_cls)
        if where_clause is not None:
            stmt = stmt.where(where_clause)
        return self._session.execute(stmt.limit(1)).first() is not None

    def _build_mysql_upsert(
        self,
        table: Table,
        row: dict[str, Any],
        conflict_columns: Sequence[str] | None,
    ) -> Any:
        columns = [column.name for column in table.columns]
        update_columns = [c for c in columns if c not in (conflict_columns or [])]
        if not update_columns:
            update_columns = columns
        column_list = ", ".join(columns)
        value_placeholders = ", ".join(f":{column}" for column in columns)
        update_clause = ", ".join(f"{column} = VALUES({column})" for column in update_columns)
        return text(
            f"INSERT INTO {table.name} ({column_list}) VALUES ({value_placeholders}) "
            f"ON DUPLICATE KEY UPDATE {update_clause}"
        )

    def _build_sqlite_upsert(
        self,
        table: Table,
        row: dict[str, Any],
        conflict_columns: Sequence[str] | None,
    ) -> Any:
        columns = [column.name for column in table.columns]
        update_columns = [c for c in columns if c not in (conflict_columns or [])]
        if not update_columns:
            update_columns = columns
        column_list = ", ".join(columns)
        value_placeholders = ", ".join(f":{column}" for column in columns)
        conflict_list = ", ".join(conflict_columns or [])
        update_clause = ", ".join(f"{column} = excluded.{column}" for column in update_columns)
        return text(
            f"INSERT INTO {table.name} ({column_list}) VALUES ({value_placeholders}) "
            f"ON CONFLICT ({conflict_list}) DO UPDATE SET {update_clause}"
        )

    def __enter__(self) -> "SQLAlchemyLoadRepository":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        if exc_type is None:
            self.commit()
        else:
            self.rollback()
