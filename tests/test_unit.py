"""Aşama 1: pytest ile saf Python birim testleri (veritabanından bağımsız)."""

import pytest

from validators import (
    calculate_open_workload,
    normalize_project_name,
    valid_text,
    validate_effort_points,
    validate_email,
    validate_person_name,
    validate_project_name,
    validate_project_name_with_error,
    validate_task_title,
)


# KK-01 (Ad zorunlu), KK-02 (Boşluk temizliği), KK-03 (1-100 karakter sınırı)
@pytest.mark.parametrize(
    "name, expected",
    [
        ("Web Sitesi", True),
        ("  Web Sitesi  ", True),
        ("", False),
        ("   ", False),
        ("A" * 100, True),
        ("  " + ("A" * 100) + "  ", True),
        ("A" * 101, False),
        ("  " + ("A" * 101) + "  ", False),
        (None, False),
        (12345, False),
    ],
)
def test_project_name(name, expected):
    assert validate_project_name(name) is expected


# KK-02: Adın başındaki ve sonundaki boşluklar temizlenir
def test_normalize_project_name_trims_whitespace():
    assert normalize_project_name("   Yapay Zeka Laboratuvarı   ") == "Yapay Zeka Laboratuvarı"
    assert normalize_project_name("\tMobil Uygulama\n") == "Mobil Uygulama"
    assert normalize_project_name(None) is None


# KK-07: Geçersiz girdilerde anlaşılır hata mesajı üretilir
def test_validate_project_name_returns_clear_error_messages():
    valid_empty, cleaned_empty, error_empty = validate_project_name_with_error("   ")
    assert valid_empty is False
    assert cleaned_empty is None
    assert error_empty == "Proje adı boş bırakılamaz."

    valid_long, cleaned_long, error_long = validate_project_name_with_error("A" * 101)
    assert valid_long is False
    assert cleaned_long is None
    assert "100" in error_long


# Bölüm 7 Refactoring: Ortak valid_text, kişi adı ve görev başlığı (1-150) sınırları
def test_refactored_text_and_email_validators():
    assert valid_text("Merhaba", 10) is True
    assert validate_person_name("Ayşe Yılmaz") is True
    assert validate_person_name("   ") is False
    assert validate_email("ayse@ornek.com") is True
    assert validate_email("gecersiz-eposta") is False
    assert validate_task_title("A" * 150) is True
    assert validate_task_title("A" * 151) is False


# Bölüm 5 Kuralı: İş yükü puanı yalnızca 1, 2, 3, 5, 8, 13 değerlerini kabul eder
@pytest.mark.parametrize(
    "points, expected",
    [
        (1, True),
        (2, True),
        (3, True),
        (5, True),
        (8, True),
        (13, True),
        (0, False),
        (4, False),
        (7, False),
        (21, False),
        (True, False),
        ("5", False),
    ],
)
def test_effort_points_validation(points, expected):
    assert validate_effort_points(points) is expected


# Bölüm 5 & 6 Kuralı: Açık iş yükü yalnızca seçili projedeki tamamlanmamış görevleri toplar
def test_calculate_open_workload_rules():
    tasks = [
        {"project_id": 1, "assignee_id": 10, "status": "Yapılacak", "effort_points": 3},
        {"project_id": 1, "assignee_id": 10, "status": "Devam Ediyor", "effort_points": 5},
        {"project_id": 1, "assignee_id": 10, "status": "Tamamlandı", "effort_points": 8},
        {"project_id": 1, "assignee_id": None, "status": "Yapılacak", "effort_points": 2},
        {"project_id": 2, "assignee_id": 10, "status": "Yapılacak", "effort_points": 13},
    ]
    # Ayşe (id=10) proje 1'de: 3 + 5 = 8 (Tamamlandı=8 ve proje 2'deki 13 hariç)
    assert calculate_open_workload(tasks, project_id=1, assignee_id=10) == 8
    # Proje 1'deki atanmamış görevler: 2 puan
    assert calculate_open_workload(tasks, project_id=1, only_unassigned=True) == 2
    # Proje 1'deki toplam açık iş yükü: 8 + 2 = 10 puan
    assert calculate_open_workload(tasks, project_id=1) == 10
