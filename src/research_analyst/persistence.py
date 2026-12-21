"""Persistence abstraction: one Repository protocol, in-memory + SQLite.

SQLite stores a JSON payload plus indexed columns (id/topic/created_at) —
enough for lookup/listing without an ORM. Swap in Postgres by implementing
the same protocol; services never see SQL.
"""
from __future__ import annotations

import json
import sqlite3
import threading
from typing import Protocol

from .errors import NotFoundError, PersistenceError
from .models import ResearchReport, Source


class Repository(Protocol):
    def save_source(self, source: Source) -> None: ...
    def get_source(self, source_id: str) -> Source: ...
    def list_sources(self) -> list[Source]: ...
    def save_report(self, report: ResearchReport) -> None: ...
    def get_report_dict(self, report_id: str) -> dict: ...
    def list_reports(self) -> list[dict]: ...
    def close(self) -> None: ...


class InMemoryRepository:
    def __init__(self) -> None:
        self._sources: dict[str, Source] = {}
        self._reports: dict[str, dict] = {}

    def save_source(self, source: Source) -> None:
        self._sources[source.id] = source

    def get_source(self, source_id: str) -> Source:
        if source_id not in self._sources:
            raise NotFoundError(f"source {source_id!r} not found")
        return self._sources[source_id]

    def list_sources(self) -> list[Source]:
        return list(self._sources.values())

    def save_report(self, report: ResearchReport) -> None:
        self._reports[report.id] = report.to_dict()

    def get_report_dict(self, report_id: str) -> dict:
        if report_id not in self._reports:
            raise NotFoundError(f"report {report_id!r} not found")
        return self._reports[report_id]

    def list_reports(self) -> list[dict]:
        return [{"id": r["id"], "topic": r["topic"], "created_at": r["created_at"],
                 "verified_claims": r["verified_claims"]} for r in self._reports.values()]

    def close(self) -> None:
        pass


class SQLiteRepository:
    def __init__(self, path: str = ":memory:") -> None:
        try:
            self._conn = sqlite3.connect(path, check_same_thread=False)
        except sqlite3.Error as exc:
            raise PersistenceError(f"cannot open database {path!r}: {exc}") from exc
        self._lock = threading.Lock()
        with self._lock, self._conn:
            self._conn.executescript(
                """CREATE TABLE IF NOT EXISTS sources(
                     id TEXT PRIMARY KEY, title TEXT, credibility REAL, payload TEXT);
                   CREATE TABLE IF NOT EXISTS reports(
                     id TEXT PRIMARY KEY, topic TEXT, created_at TEXT, payload TEXT);
                   CREATE INDEX IF NOT EXISTS idx_reports_topic ON reports(topic);""")

    def save_source(self, source: Source) -> None:
        with self._lock, self._conn:
            self._conn.execute(
                "INSERT OR REPLACE INTO sources VALUES (?,?,?,?)",
                (source.id, source.title, source.credibility, json.dumps(source.to_dict())))

    def get_source(self, source_id: str) -> Source:
        row = self._conn.execute("SELECT payload FROM sources WHERE id=?", (source_id,)).fetchone()
        if not row:
            raise NotFoundError(f"source {source_id!r} not found")
        return Source.from_dict(json.loads(row[0]))

    def list_sources(self) -> list[Source]:
        rows = self._conn.execute("SELECT payload FROM sources ORDER BY id").fetchall()
        return [Source.from_dict(json.loads(r[0])) for r in rows]

    def save_report(self, report: ResearchReport) -> None:
        with self._lock, self._conn:
            self._conn.execute(
                "INSERT OR REPLACE INTO reports VALUES (?,?,?,?)",
                (report.id, report.topic, report.created_at, json.dumps(report.to_dict())))

    def get_report_dict(self, report_id: str) -> dict:
        row = self._conn.execute("SELECT payload FROM reports WHERE id=?", (report_id,)).fetchone()
        if not row:
            raise NotFoundError(f"report {report_id!r} not found")
        return json.loads(row[0])

    def list_reports(self) -> list[dict]:
        rows = self._conn.execute(
            "SELECT id, topic, created_at, payload FROM reports ORDER BY created_at").fetchall()
        return [{"id": r[0], "topic": r[1], "created_at": r[2],
                 "verified_claims": json.loads(r[3])["verified_claims"]} for r in rows]

    def close(self) -> None:
        self._conn.close()


def make_repository(db_path: str) -> Repository:
    """':memory:' -> in-memory repo; anything else -> SQLite file."""
    return InMemoryRepository() if db_path == ":memory:" else SQLiteRepository(db_path)
