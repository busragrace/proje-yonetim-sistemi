"""İş kuralları, doğrulama ve açık iş yükü hesaplama fonksiyonları (saf Python).

Bölüm 5, Bölüm 6 ve Bölüm 7 (Refactoring: ortak valid_text fonksiyonu) kurallarına uygundur.
"""

from __future__ import annotations

import re
from typing import Any, Dict, Iterable, List, Optional, Tuple

MIN_TEXT_LENGTH = 1
MAX_PROJECT_NAME_LENGTH = 100
MAX_PERSON_NAME_LENGTH = 100
MAX_TASK_TITLE_LENGTH = 150

ALLOWED_PRIORITIES = ("Düşük", "Orta", "Yüksek")
ALLOWED_STATUSES = ("Yapılacak", "Devam Ediyor", "Tamamlandı")
ALLOWED_EFFORT_POINTS = (1, 2, 3, 5, 8, 13)

_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def normalize_text(value: object) -> Optional[str]:
    """Metnin başındaki ve sonundaki boşlukları temizler; metin değilse None döndürür."""
    if not isinstance(value, str):
        return None
    return value.strip()


def normalize_project_name(name: object) -> Optional[str]:
    """Proje adının başındaki ve sonundaki boşlukları temizler (KK-02)."""
    return normalize_text(name)


def valid_text(value: object, max_length: int) -> bool:
    """Bölüm 7 Refactoring: Ortak metin doğrulama fonksiyonu (1..max_length karakter)."""
    cleaned = normalize_text(value)
    if cleaned is None:
        return False
    return MIN_TEXT_LENGTH <= len(cleaned) <= max_length


def validate_project_name_with_error(name: object) -> Tuple[bool, Optional[str], Optional[str]]:
    """Proje adını doğrular ve (geçerli_mi, temiz_ad, hata_mesajı) döndürür."""
    cleaned = normalize_text(name)
    if cleaned is None:
        return False, None, "Proje adı metin olarak girilmelidir."
    if len(cleaned) < MIN_TEXT_LENGTH:
        return False, None, "Proje adı boş bırakılamaz."
    if len(cleaned) > MAX_PROJECT_NAME_LENGTH:
        return (
            False,
            None,
            f"Proje adı en fazla {MAX_PROJECT_NAME_LENGTH} karakter olabilir.",
        )
    return True, cleaned, None


def validate_project_name(name: object) -> bool:
    """Proje adının geçerliliğini (1–100 karakter) döndürür."""
    return valid_text(name, MAX_PROJECT_NAME_LENGTH)


def validate_person_name(name: object) -> bool:
    """Kişi adının geçerliliğini (1–100 karakter) döndürür."""
    return valid_text(name, MAX_PERSON_NAME_LENGTH)


def validate_email(email: object) -> bool:
    """E-posta adresinin geçerli biçimde olup olmadığını döndürür."""
    cleaned = normalize_text(email)
    if cleaned is None or not cleaned:
        return False
    return bool(_EMAIL_PATTERN.match(cleaned))


def validate_person_with_error(
    name: object, email: object
) -> Tuple[bool, Optional[str], Optional[str], Optional[str]]:
    """Kişi adı ve e-postasını doğrular: (geçerli_mi, temiz_ad, temiz_eposta, hata)."""
    cleaned_name = normalize_text(name)
    if cleaned_name is None or len(cleaned_name) < MIN_TEXT_LENGTH:
        return False, None, None, "Kişi adı boş bırakılamaz."
    if len(cleaned_name) > MAX_PERSON_NAME_LENGTH:
        return (
            False,
            None,
            None,
            f"Kişi adı en fazla {MAX_PERSON_NAME_LENGTH} karakter olabilir.",
        )

    cleaned_email = normalize_text(email)
    if cleaned_email is None or not cleaned_email:
        return False, None, None, "E-posta adresi zorunludur."
    cleaned_email = cleaned_email.lower()
    if not _EMAIL_PATTERN.match(cleaned_email):
        return False, None, None, "Geçerli bir e-posta adresi girin."

    return True, cleaned_name, cleaned_email, None


def validate_task_title(title: object) -> bool:
    """Görev başlığının geçerliliğini (1–150 karakter) döndürür."""
    return valid_text(title, MAX_TASK_TITLE_LENGTH)


def validate_effort_points(points: object) -> bool:
    """İş yükü puanının yalnızca 1, 2, 3, 5, 8, 13 değerlerinden biri olduğunu kontrol eder."""
    if isinstance(points, bool) or not isinstance(points, int):
        return False
    return points in ALLOWED_EFFORT_POINTS


def validate_priority(priority: object) -> bool:
    """Önem düzeyinin Düşük, Orta veya Yüksek olduğunu kontrol eder."""
    return isinstance(priority, str) and priority in ALLOWED_PRIORITIES


def validate_status(status: object) -> bool:
    """Görev durumunun Yapılacak, Devam Ediyor veya Tamamlandı olduğunu kontrol eder."""
    return isinstance(status, str) and status in ALLOWED_STATUSES


def validate_task_create(
    title: object, priority: object, effort_points: object
) -> Tuple[bool, Optional[Dict[str, Any]], Optional[str]]:
    """Yeni görev oluşturma verilerini doğrular."""
    cleaned_title = normalize_text(title)
    if cleaned_title is None or len(cleaned_title) < MIN_TEXT_LENGTH:
        return False, None, "Görev başlığı boş bırakılamaz."
    if len(cleaned_title) > MAX_TASK_TITLE_LENGTH:
        return (
            False,
            None,
            f"Görev başlığı en fazla {MAX_TASK_TITLE_LENGTH} karakter olabilir.",
        )

    if not validate_priority(priority):
        return (
            False,
            None,
            "Önem düzeyi yalnızca Düşük, Orta veya Yüksek olabilir.",
        )

    if isinstance(effort_points, str) and effort_points.strip().isdigit():
        effort_points = int(effort_points.strip())

    if not validate_effort_points(effort_points):
        return (
            False,
            None,
            "İş yükü puanı yalnızca 1, 2, 3, 5, 8 veya 13 olabilir.",
        )

    return (
        True,
        {
            "title": cleaned_title,
            "priority": priority,
            "effort_points": effort_points,
            "status": "Yapılacak",
        },
        None,
    )


def calculate_open_workload(
    tasks: Iterable[Dict[str, Any]],
    project_id: Optional[int] = None,
    assignee_id: Optional[int] = None,
    only_unassigned: bool = False,
) -> int:
    """Seçili projedeki tamamlanmamış görevlerin açık iş yükü puan toplamını hesaplar.

    Bölüm 5 & Bölüm 6 kuralları:
    - Tamamlandı durumundaki görevler açık iş yüküne dahil edilmez.
    - Belirli bir proje verilmişse yalnızca o projedeki görevler toplanır.
    - Kişisel yük hesaplanırken yalnızca o kişiye atanmış görevler toplanır.
    - Atanmamış görevlerin açık puan toplamı ayrıca hesaplanabilir (only_unassigned=True).
    """
    total = 0
    for task in tasks:
        if task.get("status") == "Tamamlandı":
            continue
        if project_id is not None and task.get("project_id") != project_id:
            continue
        if only_unassigned:
            if task.get("assignee_id") is not None:
                continue
        elif assignee_id is not None:
            if task.get("assignee_id") != assignee_id:
                continue
        total += int(task.get("effort_points", 0))
    return total


def build_project_workload_summary(
    members: List[Dict[str, Any]],
    tasks: List[Dict[str, Any]],
    project_id: int,
) -> Dict[str, Any]:
    """Proje üyeleri ve atanmamış görevler için açık iş yükü özetini oluşturur."""
    member_workloads = []
    for member in members:
        open_points = calculate_open_workload(
            tasks,
            project_id=project_id,
            assignee_id=member["id"],
        )
        open_count = sum(
            1
            for task in tasks
            if task.get("project_id") == project_id
            and task.get("assignee_id") == member["id"]
            and task.get("status") != "Tamamlandı"
        )
        member_workloads.append(
            {
                "person_id": member["id"],
                "name": member["name"],
                "email": member["email"],
                "open_points": open_points,
                "open_task_count": open_count,
            }
        )

    unassigned_points = calculate_open_workload(
        tasks,
        project_id=project_id,
        only_unassigned=True,
    )
    unassigned_count = sum(
        1
        for task in tasks
        if task.get("project_id") == project_id
        and task.get("assignee_id") is None
        and task.get("status") != "Tamamlandı"
    )
    total_open_points = calculate_open_workload(tasks, project_id=project_id)

    return {
        "project_id": project_id,
        "members": member_workloads,
        "unassigned_open_points": unassigned_points,
        "unassigned_open_task_count": unassigned_count,
        "total_open_points": total_open_points,
    }
