"""Veritabanı bağlantısı, şema kurulumu ve veri erişim katmanı (SQLite)."""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional

from flask import Flask, g

SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"


def get_db(app: Flask) -> sqlite3.Connection:
    """Mevcut HTTP isteği için yabancı anahtarları etkin SQLite bağlantısını döndürür."""
    if "db" not in g:
        conn = sqlite3.connect(app.config["DATABASE"])
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        g.db = conn
    return g.db


def close_db(_error: Optional[BaseException] = None) -> None:
    """İstek bitiminde SQLite bağlantısını güvenle kapatır."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db(db_path: str) -> None:
    """Mevcut verileri koruyarak eksik tabloları schema.sql üzerinden oluşturur."""
    parent_dir = os.path.dirname(os.path.abspath(db_path))
    if parent_dir:
        os.makedirs(parent_dir, exist_ok=True)

    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    conn = sqlite3.connect(db_path)
    try:
        conn.executescript(schema_sql)
        conn.commit()
    finally:
        conn.close()


def serialize_project(row: sqlite3.Row) -> Dict[str, Any]:
    return {
        "id": row["id"],
        "name": row["name"],
        "created_at": row["created_at"],
    }


def serialize_person(row: sqlite3.Row) -> Dict[str, Any]:
    return {
        "id": row["id"],
        "name": row["name"],
        "email": row["email"],
        "created_at": row["created_at"],
    }


def serialize_task(row: sqlite3.Row) -> Dict[str, Any]:
    return {
        "id": row["id"],
        "project_id": row["project_id"],
        "title": row["title"],
        "priority": row["priority"],
        "status": row["status"],
        "effort_points": row["effort_points"],
        "assignee_id": row["assignee_id"],
        "assignee_name": row["assignee_name"],
        "created_at": row["created_at"],
    }


def fetch_projects(db: sqlite3.Connection) -> List[Dict[str, Any]]:
    rows = db.execute(
        "SELECT id, name, created_at FROM projects ORDER BY id DESC"
    ).fetchall()
    return [serialize_project(row) for row in rows]


def fetch_project_by_id(db: sqlite3.Connection, project_id: int) -> Optional[Dict[str, Any]]:
    row = db.execute(
        "SELECT id, name, created_at FROM projects WHERE id = ?",
        (project_id,),
    ).fetchone()
    return serialize_project(row) if row else None


def fetch_people(db: sqlite3.Connection) -> List[Dict[str, Any]]:
    rows = db.execute(
        "SELECT id, name, email, created_at FROM people ORDER BY id ASC"
    ).fetchall()
    return [serialize_person(row) for row in rows]


def fetch_person_by_id(db: sqlite3.Connection, person_id: int) -> Optional[Dict[str, Any]]:
    row = db.execute(
        "SELECT id, name, email, created_at FROM people WHERE id = ?",
        (person_id,),
    ).fetchone()
    return serialize_person(row) if row else None


def fetch_project_members(db: sqlite3.Connection, project_id: int) -> List[Dict[str, Any]]:
    rows = db.execute(
        """
        SELECT p.id, p.name, p.email, p.created_at
        FROM project_members pm
        JOIN people p ON p.id = pm.person_id
        WHERE pm.project_id = ?
        ORDER BY p.name ASC
        """,
        (project_id,),
    ).fetchall()
    return [serialize_person(row) for row in rows]


def is_project_member(db: sqlite3.Connection, project_id: int, person_id: int) -> bool:
    row = db.execute(
        "SELECT 1 FROM project_members WHERE project_id = ? AND person_id = ?",
        (project_id, person_id),
    ).fetchone()
    return row is not None


def fetch_project_tasks(db: sqlite3.Connection, project_id: int) -> List[Dict[str, Any]]:
    rows = db.execute(
        """
        SELECT
            t.id,
            t.project_id,
            t.title,
            t.priority,
            t.status,
            t.effort_points,
            t.assignee_id,
            p.name AS assignee_name,
            t.created_at
        FROM tasks t
        LEFT JOIN people p ON p.id = t.assignee_id
        WHERE t.project_id = ?
        ORDER BY t.id DESC
        """,
        (project_id,),
    ).fetchall()
    return [serialize_task(row) for row in rows]


def fetch_task_by_id(db: sqlite3.Connection, task_id: int) -> Optional[Dict[str, Any]]:
    row = db.execute(
        """
        SELECT
            t.id,
            t.project_id,
            t.title,
            t.priority,
            t.status,
            t.effort_points,
            t.assignee_id,
            p.name AS assignee_name,
            t.created_at
        FROM tasks t
        LEFT JOIN people p ON p.id = t.assignee_id
        WHERE t.id = ?
        """,
        (task_id,),
    ).fetchone()
    return serialize_task(row) if row else None
