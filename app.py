"""BİL4040 - Proje ve Görev Yönetim Sistemi Flask Uygulaması.

Bölüm 5 (Mimari & Veri Modeli), Bölüm 6 (Proje Yönetimi), Bölüm 7 (Kişi Yönetimi & Refactoring)
ve Bölüm 8 (Otomatik Testler) gereksinimlerini tek bir katmanlı Flask uygulamasında birleştirir.
"""

from __future__ import annotations

import os
import sqlite3
from typing import Any, Dict, Optional

from flask import Flask, jsonify, render_template, request

from db import (
    close_db,
    fetch_people,
    fetch_person_by_id,
    fetch_project_by_id,
    fetch_project_members,
    fetch_project_tasks,
    fetch_projects,
    fetch_task_by_id,
    get_db,
    init_db,
    is_project_member,
)
from validators import (
    ALLOWED_EFFORT_POINTS,
    ALLOWED_PRIORITIES,
    ALLOWED_STATUSES,
    build_project_workload_summary,
    validate_effort_points,
    validate_person_with_error,
    validate_priority,
    validate_project_name_with_error,
    validate_status,
    validate_task_create,
)


def _parse_optional_int(value: Any) -> Optional[int]:
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        raise ValueError("Geçersiz sayısal değer.")
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.strip().isdigit():
        return int(value.strip())
    raise ValueError("Geçersiz sayısal değer.")


def create_app(test_config: Optional[Dict[str, Any]] = None) -> Flask:
    """Yapılandırılabilir SQLite veritabanı yoluna sahip Flask uygulama fabrikası."""
    app = Flask(__name__)

    default_db = os.environ.get(
        "PROJECT_DB_PATH",
        os.path.join(app.root_path, "projects.db"),
    )
    app.config.from_mapping(DATABASE=default_db)

    if test_config is not None:
        app.config.update(test_config)

    init_db(app.config["DATABASE"])
    app.teardown_appcontext(close_db)

    @app.get("/")
    def index() -> str:
        db = get_db(app)
        projects = fetch_projects(db)
        people = fetch_people(db)
        return render_template(
            "index.html",
            projects=projects,
            people=people,
            priorities=ALLOWED_PRIORITIES,
            statuses=ALLOWED_STATUSES,
            effort_points=ALLOWED_EFFORT_POINTS,
        )

    # ------------------------------------------------------------------
    # Projeler API (Bölüm 6 & Test Laboratuvarı)
    # ------------------------------------------------------------------
    @app.get("/api/projects")
    def list_projects():
        db = get_db(app)
        return jsonify(fetch_projects(db)), 200

    @app.post("/api/projects")
    def create_project():
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return jsonify({"error": "Geçerli bir JSON verisi gönderilmelidir."}), 400

        is_valid, cleaned_name, error_message = validate_project_name_with_error(
            payload.get("name")
        )
        if not is_valid or cleaned_name is None:
            return jsonify({"error": error_message or "Geçersiz proje adı."}), 400

        db = get_db(app)
        cursor = db.execute("INSERT INTO projects (name) VALUES (?)", (cleaned_name,))
        db.commit()
        project = fetch_project_by_id(db, int(cursor.lastrowid))
        return jsonify(project), 201

    # ------------------------------------------------------------------
    # Kişiler API (Bölüm 7)
    # ------------------------------------------------------------------
    @app.get("/api/people")
    def list_people():
        db = get_db(app)
        return jsonify(fetch_people(db)), 200

    @app.post("/api/people")
    def create_person():
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return jsonify({"error": "Geçerli bir JSON verisi gönderilmelidir."}), 400

        is_valid, cleaned_name, cleaned_email, error_message = validate_person_with_error(
            payload.get("name"), payload.get("email")
        )
        if not is_valid or cleaned_name is None or cleaned_email is None:
            return jsonify({"error": error_message or "Geçersiz kişi bilgisi."}), 400

        db = get_db(app)
        try:
            cursor = db.execute(
                "INSERT INTO people (name, email) VALUES (?, ?)",
                (cleaned_name, cleaned_email),
            )
            db.commit()
        except sqlite3.IntegrityError:
            return (
                jsonify({"error": "Bu e-posta adresiyle kayıtlı bir kişi zaten var."}),
                409,
            )

        person = fetch_person_by_id(db, int(cursor.lastrowid))
        return jsonify(person), 201

    # ------------------------------------------------------------------
    # Proje Üyelikleri API (Bölüm 5 & 6)
    # ------------------------------------------------------------------
    @app.get("/api/projects/<int:project_id>/members")
    def list_project_members(project_id: int):
        db = get_db(app)
        if fetch_project_by_id(db, project_id) is None:
            return jsonify({"error": "Proje bulunamadı."}), 404
        return jsonify(fetch_project_members(db, project_id)), 200

    @app.post("/api/projects/<int:project_id>/members")
    def add_project_member(project_id: int):
        db = get_db(app)
        if fetch_project_by_id(db, project_id) is None:
            return jsonify({"error": "Proje bulunamadı."}), 404

        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return jsonify({"error": "Geçerli bir JSON verisi gönderilmelidir."}), 400

        try:
            person_id = _parse_optional_int(payload.get("person_id"))
        except ValueError:
            return jsonify({"error": "Geçerli bir kişi seçilmelidir."}), 400

        if person_id is None:
            return jsonify({"error": "Üye eklenecek kişi seçilmelidir."}), 400

        person = fetch_person_by_id(db, person_id)
        if person is None:
            return jsonify({"error": "Kişi bulunamadı."}), 404

        try:
            db.execute(
                "INSERT INTO project_members (project_id, person_id) VALUES (?, ?)",
                (project_id, person_id),
            )
            db.commit()
        except sqlite3.IntegrityError:
            return jsonify({"error": "Bu kişi zaten bu projenin üyesi."}), 409

        return jsonify(person), 201

    # ------------------------------------------------------------------
    # Görevler ve 3 Sütunlu Pano API (Bölüm 5 & 6)
    # ------------------------------------------------------------------
    @app.get("/api/projects/<int:project_id>/tasks")
    def list_project_tasks(project_id: int):
        db = get_db(app)
        if fetch_project_by_id(db, project_id) is None:
            return jsonify({"error": "Proje bulunamadı."}), 404

        tasks = fetch_project_tasks(db, project_id)
        priority_filter = request.args.get("priority")
        if priority_filter and validate_priority(priority_filter):
            tasks = [t for t in tasks if t["priority"] == priority_filter]
        return jsonify(tasks), 200

    @app.post("/api/projects/<int:project_id>/tasks")
    def create_task(project_id: int):
        db = get_db(app)
        if fetch_project_by_id(db, project_id) is None:
            return jsonify({"error": "Proje bulunamadı."}), 404

        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return jsonify({"error": "Geçerli bir JSON verisi gönderilmelidir."}), 400

        is_valid, cleaned_task, error_message = validate_task_create(
            payload.get("title"),
            payload.get("priority", "Orta"),
            payload.get("effort_points"),
        )
        if not is_valid or cleaned_task is None:
            return jsonify({"error": error_message or "Geçersiz görev bilgisi."}), 400

        try:
            assignee_id = _parse_optional_int(payload.get("assignee_id"))
        except ValueError:
            return jsonify({"error": "Geçersiz atanan kişi bilgisi."}), 400

        if assignee_id is not None:
            if fetch_person_by_id(db, assignee_id) is None:
                return jsonify({"error": "Atanmak istenen kişi sistemde kayıtlı değil."}), 404
            if not is_project_member(db, project_id, assignee_id):
                return (
                    jsonify({"error": "Görev yalnızca bu projenin üyelerine atanabilir."}),
                    400,
                )

        cursor = db.execute(
            """
            INSERT INTO tasks (project_id, title, priority, status, effort_points, assignee_id)
            VALUES (?, ?, ?, 'Yapılacak', ?, ?)
            """,
            (
                project_id,
                cleaned_task["title"],
                cleaned_task["priority"],
                cleaned_task["effort_points"],
                assignee_id,
            ),
        )
        db.commit()
        task = fetch_task_by_id(db, int(cursor.lastrowid))
        return jsonify(task), 201

    @app.patch("/api/tasks/<int:task_id>")
    def update_task(task_id: int):
        db = get_db(app)
        existing = fetch_task_by_id(db, task_id)
        if existing is None:
            return jsonify({"error": "Görev bulunamadı."}), 404

        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return jsonify({"error": "Geçerli bir JSON verisi gönderilmelidir."}), 400

        new_status = existing["status"]
        if "status" in payload:
            if not validate_status(payload["status"]):
                return (
                    jsonify(
                        {
                            "error": "Durum yalnızca Yapılacak, Devam Ediyor veya Tamamlandı olabilir."
                        }
                    ),
                    400,
                )
            new_status = payload["status"]

        new_priority = existing["priority"]
        if "priority" in payload:
            if not validate_priority(payload["priority"]):
                return (
                    jsonify(
                        {
                            "error": "Önem düzeyi yalnızca Düşük, Orta veya Yüksek olabilir."
                        }
                    ),
                    400,
                )
            new_priority = payload["priority"]

        new_points = existing["effort_points"]
        if "effort_points" in payload:
            raw_pts = payload["effort_points"]
            if isinstance(raw_pts, str) and raw_pts.strip().isdigit():
                raw_pts = int(raw_pts.strip())
            if not validate_effort_points(raw_pts):
                return (
                    jsonify(
                        {
                            "error": "İş yükü puanı yalnızca 1, 2, 3, 5, 8 veya 13 olabilir."
                        }
                    ),
                    400,
                )
            new_points = raw_pts

        new_assignee_id = existing["assignee_id"]
        if "assignee_id" in payload:
            try:
                parsed_assignee = _parse_optional_int(payload["assignee_id"])
            except ValueError:
                return jsonify({"error": "Geçersiz atanan kişi bilgisi."}), 400

            if parsed_assignee is not None:
                if fetch_person_by_id(db, parsed_assignee) is None:
                    return jsonify({"error": "Atanmak istenen kişi sistemde kayıtlı değil."}), 404
                if not is_project_member(db, existing["project_id"], parsed_assignee):
                    return (
                        jsonify(
                            {"error": "Görev yalnızca bu projenin üyelerine atanabilir."}
                        ),
                        400,
                    )
            new_assignee_id = parsed_assignee

        db.execute(
            """
            UPDATE tasks
            SET status = ?, priority = ?, effort_points = ?, assignee_id = ?
            WHERE id = ?
            """,
            (new_status, new_priority, new_points, new_assignee_id, task_id),
        )
        db.commit()
        return jsonify(fetch_task_by_id(db, task_id)), 200

    # ------------------------------------------------------------------
    # Açık İş Yükü Özeti API (Bölüm 5 & 6)
    # ------------------------------------------------------------------
    @app.get("/api/projects/<int:project_id>/workload")
    def get_project_workload(project_id: int):
        db = get_db(app)
        if fetch_project_by_id(db, project_id) is None:
            return jsonify({"error": "Proje bulunamadı."}), 404

        members = fetch_project_members(db, project_id)
        tasks = fetch_project_tasks(db, project_id)
        summary = build_project_workload_summary(members, tasks, project_id)
        return jsonify(summary), 200

    return app


if __name__ == "__main__":
    host = os.environ.get("FLASK_HOST", "127.0.0.1")
    port = int(os.environ.get("FLASK_PORT", "5000"))
    create_app().run(host=host, port=port, debug=False)
