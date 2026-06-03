from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import quote

from config import paths
from storage.importer import ensure_sqlite_state, resolve_primary_platform_from_config
from storage.pagination import PageRequest, PageResult, page_result_from_limit_plus_one

DEFAULT_QUERY_STEP_LIMIT = 250_000


class ReadOnlyQueryError(ValueError):
    def __init__(self, message: str, *, code: str = "query_error") -> None:
        super().__init__(message)
        self.code = code


@dataclass
class ReadOnlyQuery:
    """Helper for executing read-only SQLite queries against the state DB.

    The connection is opened in read-only mode via a SQLite URI so that no
    accidental writes can corrupt the underlying state database.
    """

    db_path: Path
    step_limit: int = DEFAULT_QUERY_STEP_LIMIT

    def _connect(self) -> sqlite3.Connection:
        # Open in read-only mode using a file: URI. ``quote`` escapes any
        # characters in the path that are not URI-safe (e.g. spaces) so that
        # paths with special characters do not break the connection string.
        uri = f"file:{quote(str(self.db_path))}?mode=ro"
        conn = sqlite3.connect(uri, uri=True)
        conn.row_factory = sqlite3.Row
        return conn

    def execute(self, sql: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
        if not isinstance(sql, str) or not sql.strip():
            raise ReadOnlyQueryError("SQL must be a non-empty string", code="empty_sql")

        conn = self._connect()
        try:
            # Enforce a step limit so a runaway query cannot hang the process.
            # ``set_progress_handler`` raises ``sqlite3.OperationalError`` from
            # within the C layer when the callback returns a truthy value.
            steps = {"count": 0}

            def _progress() -> int:
                steps["count"] += 1
                return 1 if steps["count"] > self.step_limit else 0

            if self.step_limit > 0:
                # Trigger the handler every 1000 VM instructions.
                conn.set_progress_handler(_progress, 1000)

            try:
                cursor = conn.execute(sql, params)
            except sqlite3.OperationalError as exc:
                raise ReadOnlyQueryError(str(exc), code="operational_error") from exc

            rows = [dict(row) for row in cursor.fetchall()]
            return rows
        finally:
            # Clear the progress handler before closing to avoid leaking the
            # callback reference, then always close the connection.
            conn.set_progress_handler(None, 0)
            conn.close()
