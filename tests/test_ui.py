"""Aşama 3: Playwright ile gerçek Chromium tarayıcı (UI / E2E) testleri."""

from playwright.sync_api import Page, expect


# UI-01 | KK-01, KK-04, KK-05: Geçerli proje adını gir -> Proje Ekle -> Proje listede görünür
def test_ui_01_create_project_from_ui(page: Page, live_server_url: str):
    page.goto(live_server_url)
    page.get_by_label("Proje adı").fill("Lab Projesi")
    page.get_by_role("button", name="Proje Ekle").click()

    expect(page.get_by_text("Lab Projesi", exact=True)).to_be_visible()
    expect(page.get_by_text("1 proje", exact=True)).to_be_visible()


# UI-02 | KK-01, KK-07: Formu boş gönder -> Uyarı görünür, kayıt oluşmaz
def test_ui_02_empty_form_shows_warning_and_no_record(page: Page, live_server_url: str):
    page.goto(live_server_url)
    page.get_by_role("button", name="Proje Ekle").click()

    alert = page.get_by_role("alert")
    expect(alert).to_be_visible()
    expect(alert).to_contain_text("boş bırakılamaz")
    expect(page.get_by_text("Henüz kayıtlı proje yok.")).to_be_visible()
    expect(page.locator(".project-item")).to_have_count(0)


# UI-03 | KK-04, KK-05, KK-06: Projeyi oluştur -> sayfayı yenile -> Proje listede kalır
def test_ui_03_project_persists_after_reload(page: Page, live_server_url: str):
    page.goto(live_server_url)
    page.get_by_label("Proje adı").fill("Kalıcı Lab Projesi")
    page.get_by_role("button", name="Proje Ekle").click()

    expect(page.get_by_text("Kalıcı Lab Projesi", exact=True)).to_be_visible()

    page.reload()

    expect(page.get_by_text("Kalıcı Lab Projesi", exact=True)).to_be_visible()
    expect(page.locator(".project-item")).to_have_count(1)


# UI-04 | KK-02, KK-05: Baş ve sondaki boşluklar temizlenerek listelenir
def test_ui_04_trims_leading_and_trailing_spaces(page: Page, live_server_url: str):
    page.goto(live_server_url)
    page.get_by_label("Proje adı").fill("   Web Sitesi   ")
    page.get_by_role("button", name="Proje Ekle").click()

    expect(page.get_by_text("Web Sitesi", exact=True)).to_be_visible()


# UI-05 | Bölüm 5-7 Tam İş Akışı: Kişi ekle -> Üye ekle -> Görev oluştur -> Durum değiştir -> Açık iş yükü
def test_ui_05_full_project_member_task_board_and_workload(page: Page, live_server_url: str):
    page.goto(live_server_url)

    # 1) Proje oluştur
    page.get_by_label("Proje adı").fill("Web Sitesi")
    page.get_by_role("button", name="Proje Ekle").click()
    expect(page.locator("#selected-project-title")).to_have_text("Seçili Proje: Web Sitesi")

    # 2) Kişi kaydet (Bölüm 7)
    page.get_by_label("Kişi adı").fill("Ayşe Yılmaz")
    page.get_by_label("E-posta").fill("ayse@ornek.com")
    page.get_by_role("button", name="Kişi Ekle").click()
    expect(page.locator("#people-list")).to_contain_text("Ayşe Yılmaz")

    # 3) Kişiyi projeye üye ekle
    page.locator("#member-select").select_option(label="Ayşe Yılmaz (ayse@ornek.com)")
    page.get_by_role("button", name="Üye Ekle").click()
    expect(page.locator("#member-list")).to_contain_text("Ayşe Yılmaz")

    # 4) İki görev oluştur (3 puan ve 5 puan -> toplam açık iş yükü 8 puan)
    page.get_by_label("Görev başlığı").fill("Veritabanı şeması")
    page.get_by_label("Önem düzeyi").select_option("Yüksek")
    page.get_by_label("İş yükü puanı").select_option("3")
    page.get_by_label("Atanan üye").select_option(label="Ayşe Yılmaz")
    page.get_by_role("button", name="Görev Ekle").click()
    expect(page.locator("#col-todo-list .task-card")).to_have_count(1)

    page.get_by_label("Görev başlığı").fill("Görev panosu")
    page.get_by_label("İş yükü puanı").select_option("5")
    page.get_by_label("Atanan üye").select_option(label="Ayşe Yılmaz")
    page.get_by_role("button", name="Görev Ekle").click()

    expect(page.locator("#col-todo-list .task-card")).to_have_count(2)
    expect(page.locator("#kpi-open-points")).to_have_text("8 puan")

    # 5) 5 puanlık görevi 'Tamamlandı' yap -> açık iş yükü 3 puan olmalı ve yenilemede kalmalı
    page.get_by_label("Görev panosu durumu").select_option("Tamamlandı")
    expect(page.locator("#col-done-list .task-card")).to_have_count(1)
    expect(page.locator("#kpi-open-points")).to_have_text("3 puan")

    page.reload()
    expect(page.locator("#col-done-list .task-card")).to_have_count(1)
    expect(page.locator("#kpi-open-points")).to_have_text("3 puan")
