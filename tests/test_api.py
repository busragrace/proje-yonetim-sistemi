"""Aşama 2: Flask test client ve izole SQLite veritabanı ile API / entegrasyon testleri."""

from pathlib import Path

import pytest


# KK-01 (Ad zorunlu), KK-03 (1-100 karakter), KK-04 (SQLite kayıt)
def test_create_project(client):
    response = client.post("/api/projects", json={"name": "Web Sitesi"})
    assert response.status_code == 201
    data = response.get_json()
    assert data["name"] == "Web Sitesi"
    assert isinstance(data["id"], int)


# KK-02 (Baş/son boşluk temizliği), KK-04 (SQLite kayıt)
def test_create_project_trims_whitespace(client):
    response = client.post("/api/projects", json={"name": "   Yapay Zeka Projesi   "})
    assert response.status_code == 201
    assert response.get_json()["name"] == "Yapay Zeka Projesi"


# KK-01 (Ad zorunlu), KK-07 (Geçersiz girdide kayıt oluşmaz ve uyarı döner)
@pytest.mark.parametrize("invalid_name", ["", "   ", "\t\n", None])
def test_reject_empty_or_whitespace_name(client, invalid_name):
    response = client.post("/api/projects", json={"name": invalid_name})
    assert response.status_code == 400
    assert "error" in response.get_json()

    # Geçersiz girdide veritabanına kayıt oluşmadığını doğrula
    list_response = client.get("/api/projects")
    assert list_response.status_code == 200
    assert list_response.get_json() == []


# KK-03 (1-100 karakter sınırı), KK-07 (Geçersiz girdide 400 ve kayıt oluşmaz)
def test_name_length_boundaries(client):
    ok_response = client.post("/api/projects", json={"name": "A" * 100})
    assert ok_response.status_code == 201

    too_long_response = client.post("/api/projects", json={"name": "A" * 101})
    assert too_long_response.status_code == 400
    assert "100" in too_long_response.get_json()["error"]

    projects = client.get("/api/projects").get_json()
    assert len(projects) == 1


# KK-04 (SQLite kayıt), KK-05 (Kaydedilen projeler listelenir)
def test_list_projects(client):
    client.post("/api/projects", json={"name": "Birinci Proje"})
    client.post("/api/projects", json={"name": "İkinci Proje"})

    response = client.get("/api/projects")
    assert response.status_code == 200
    projects = response.get_json()
    names = [project["name"] for project in projects]
    assert "Birinci Proje" in names
    assert "İkinci Proje" in names
    assert len(projects) == 2


# Ön koşul: Test verilerinin gerçek uygulama veritabanına yazılmadığını doğrular
def test_uses_isolated_database(app, tmp_path: Path):
    db_path = Path(app.config["DATABASE"])
    assert db_path.parent == tmp_path
    assert db_path.name != "projects.db"


# Bölüm 7: Kişi kaydetme, e-posta zorunluluğu ve benzersizlik kısıtı
def test_create_people_and_unique_email(client):
    res_ok = client.post(
        "/api/people", json={"name": "Ayşe", "email": "ayse@ornek.com"}
    )
    assert res_ok.status_code == 201

    # Boş ad ve boş e-posta reddedilir
    assert (
        client.post("/api/people", json={"name": "  ", "email": "a@b.com"}).status_code
        == 400
    )
    assert (
        client.post("/api/people", json={"name": "Mehmet", "email": ""}).status_code
        == 400
    )

    # Aynı e-posta ile ikinci kayıt reddedilir (409)
    res_dup = client.post(
        "/api/people", json={"name": "Ayşe 2", "email": "AYSE@ornek.com"}
    )
    assert res_dup.status_code == 409

    people = client.get("/api/people").get_json()
    assert len(people) == 1
    assert people[0]["email"] == "ayse@ornek.com"


# Bölüm 5 (Sayfa 41) Senaryoları 1-7: Üyelik, görev atama, puan kuralı ve açık iş yükü
def test_membership_task_assignment_and_open_workload_scenarios(client):
    project_id = client.post("/api/projects", json={"name": "Web Sitesi"}).get_json()["id"]
    ayse_id = client.post(
        "/api/people", json={"name": "Ayşe", "email": "ayse@ornek.com"}
    ).get_json()["id"]
    mehmet_id = client.post(
        "/api/people", json={"name": "Mehmet", "email": "mehmet@ornek.com"}
    ).get_json()["id"]
    zeynep_id = client.post(
        "/api/people", json={"name": "Zeynep", "email": "zeynep@ornek.com"}
    ).get_json()["id"]

    # Ayşe ve Mehmet projeye üye eklenir; Zeynep üye değildir
    assert (
        client.post(f"/api/projects/{project_id}/members", json={"person_id": ayse_id}).status_code
        == 201
    )
    assert (
        client.post(f"/api/projects/{project_id}/members", json={"person_id": mehmet_id}).status_code
        == 201
    )

    # Senaryo 4: Mehmet aynı projeye ikinci kez üye eklenemez
    assert (
        client.post(f"/api/projects/{project_id}/members", json={"person_id": mehmet_id}).status_code
        == 409
    )

    # Senaryo 1: Görev proje üyesi Ayşe'ye atanır ve 'Yapılacak' durumunda başlar
    t1_res = client.post(
        f"/api/projects/{project_id}/tasks",
        json={
            "title": "Arayüz tasarımı",
            "priority": "Yüksek",
            "effort_points": 3,
            "assignee_id": ayse_id,
        },
    )
    assert t1_res.status_code == 201
    assert t1_res.get_json()["status"] == "Yapılacak"

    # Senaryo 2: Görev proje üyesi olmayan Zeynep'e atanamaz
    zeynep_res = client.post(
        f"/api/projects/{project_id}/tasks",
        json={
            "title": "Yetkisiz atama",
            "priority": "Orta",
            "effort_points": 2,
            "assignee_id": zeynep_id,
        },
    )
    assert zeynep_res.status_code == 400

    # Senaryo 3: Görev atanmamış bırakılabilir
    unassigned_res = client.post(
        f"/api/projects/{project_id}/tasks",
        json={
            "title": "Dokümantasyon",
            "priority": "Düşük",
            "effort_points": 2,
            "assignee_id": None,
        },
    )
    assert unassigned_res.status_code == 201
    assert unassigned_res.get_json()["assignee_id"] is None

    # Senaryo 5: 4 iş yükü puanı reddedilir
    bad_points_res = client.post(
        f"/api/projects/{project_id}/tasks",
        json={
            "title": "Geçersiz puanlı görev",
            "priority": "Orta",
            "effort_points": 4,
            "assignee_id": ayse_id,
        },
    )
    assert bad_points_res.status_code == 400

    # Senaryo 6: Ayşe'nin 3p Yapılacak, 5p Devam Ediyor, 8p Tamamlandı görevi -> açık yük = 8p
    t2_id = client.post(
        f"/api/projects/{project_id}/tasks",
        json={
            "title": "API geliştirme",
            "priority": "Yüksek",
            "effort_points": 5,
            "assignee_id": ayse_id,
        },
    ).get_json()["id"]
    client.patch(f"/api/tasks/{t2_id}", json={"status": "Devam Ediyor"})

    t3_id = client.post(
        f"/api/projects/{project_id}/tasks",
        json={
            "title": "Veritabanı kurulumu",
            "priority": "Orta",
            "effort_points": 8,
            "assignee_id": ayse_id,
        },
    ).get_json()["id"]
    client.patch(f"/api/tasks/{t3_id}", json={"status": "Tamamlandı"})

    workload = client.get(f"/api/projects/{project_id}/workload").get_json()
    ayse_wl = next(m for m in workload["members"] if m["person_id"] == ayse_id)
    assert ayse_wl["open_points"] == 8
    assert workload["unassigned_open_points"] == 2
    assert workload["total_open_points"] == 10

    # Senaryo 7: Ayşe'nin 5 puanlık görevi Tamamlandı yapılınca açık yük 3 puan olur
    client.patch(f"/api/tasks/{t2_id}", json={"status": "Tamamlandı"})
    workload_after = client.get(f"/api/projects/{project_id}/workload").get_json()
    ayse_wl_after = next(m for m in workload_after["members"] if m["person_id"] == ayse_id)
    assert ayse_wl_after["open_points"] == 3
    assert workload_after["total_open_points"] == 5
