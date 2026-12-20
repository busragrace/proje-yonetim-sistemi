# BİL4040 — Proje ve Görev Yönetim Sistemi (Bölüm 5, 6, 7 ve 8 Raporu)

## Aşama 0 — Uygulama Gözlem ve Mimari Bilgileri

| Gözlem | Doldurulacak Bilgi |
|---|---|
| Flask uygulama giriş dosyası | `app.py` (`create_app()` uygulama fabrikası) |
| İlgili doğrulama ve iş kuralları dosyası | `validators.py` (`valid_text`, `validate_project_name`, `validate_person_with_error`, `validate_task_create`, `calculate_open_workload`) |
| Veritabanı yapılandırması | SQLite (`schema.sql` + `db.py`; `PROJECT_DB_PATH` veya `app.config["DATABASE"]`; testlerde `tmp_path` altında izole geçici veritabanı) |
| Veritabanı tabloları | `projects`, `people` (UNIQUE `email`), `project_members` (`PRIMARY KEY (project_id, person_id)`), `tasks` (`effort_points IN (1,2,3,5,8,13)`, `status`, `priority`, `assignee_id`) |
| Uygulama adresi | `http://127.0.0.1:5000` |
| Başlatma komutu | `python app.py` (veya `BASLAT_PROJE_UYGULAMASI.bat`) |

---

## Uygulanan Ders Modülleri (Bölüm 5–7 Kapsamı)

- **Projeler (Bölüm 6):** Proje oluşturma (1–100 karakter, boşluk temizliği) ve listeleme (`GET/POST /api/projects`).
- **Kişiler ve Refactoring (Bölüm 7):** Kişi adı ve zorunlu benzersiz e-posta ile kayıt/listeleme (`GET/POST /api/people`); ortak `valid_text(value, max_length)` doğrulama fonksiyonu.
- **Proje Üyelikleri (Bölüm 5 & 6):** Kayıtlı kişileri projeye üye ekleme (`GET/POST /api/projects/<id>/members`); aynı kişinin ikinci kez eklenmesi veritabanı kısıtı ve API ile reddedilir (`409`).
- **Görevler ve 3 Sütunlu Pano (Bölüm 5 & 6):** Başlık (1–150 karakter), önem düzeyi (`Düşük`, `Orta`, `Yüksek`), göreli iş yükü puanı (`1, 2, 3, 5, 8, 13`) ve yalnızca ilgili proje üyelerine (veya atanmamış) atama (`GET/POST /api/projects/<id>/tasks`, `PATCH /api/tasks/<id>`). Yeni görev `Yapılacak` durumunda başlar; **Yapılacak / Devam Ediyor / Tamamlandı** üç sütunlu panoda yönetilir ve önem düzeyine göre filtrelenebilir.
- **Açık İş Yükü Özeti (Bölüm 5 & 6):** Kişi bazında ve atanmamış görevler için seçili projedeki yalnızca tamamlanmamış görevlerin `effort_points` toplamı (`GET /api/projects/<id>/workload`).
- **Kapsam Dışı Kurallara Uyum:** Kullanıcı girişi, yetkilendirme, bildirim, dosya eki, sürükle-bırak ve proje/kişi silme eklenmemiştir; harici arayüz kütüphanesi kullanılmamıştır.

---

## Test Düzeyleri ve Çalıştırma Sonuçları (42/42 Geçti)

| Aşama | Dosya | Komut | Sonuç |
|---|---|---|---|
| Aşama 1 — Birim Testleri | `tests/test_unit.py` | `python -m pytest tests/test_unit.py -v` | 26 passed |
| Aşama 2 — Flask API / Entegrasyon | `tests/test_api.py` | `python -m pytest tests/test_api.py -v` | 11 passed |
| Aşama 3 — Playwright Tarayıcı Testleri | `tests/test_ui.py` | `python -m pytest tests/test_ui.py --headed -v` | 5 passed |

---

## Kabul Kriteri – Test İzlenebilirliği (Proje Oluşturma ve Listeleme)

| Kabul Kriteri | Birim (`test_unit.py`) | API (`test_api.py`) | Tarayıcı (`test_ui.py`) |
|---|:---:|:---:|:---:|
| **KK-01** Ad zorunlu | ☑ | ☑ | ☑ |
| **KK-02** Boşluk temizliği | ☑ | ☑ | ☑ |
| **KK-03** Uzunluk 1–100 | ☑ | ☑ | ☐ |
| **KK-04** SQLite kayıt | — | ☑ | ☑ |
| **KK-05** Listeleme | — | ☑ | ☑ |
| **KK-06** Yenileme sonrası kalıcılık | — | — | ☑ |
| **KK-07** Hata ve uyarı | ☑ | ☑ | ☑ |

---

## Aşama 4 — Hata Analizi ve Kısa Değerlendirme

| Alan | Öğrenci Yanıtı |
|---|---|
| Başarısız test | `tests/test_ui.py::test_ui_05_full_project_member_task_board_and_workload` |
| İlgili kabul kriteri | UI görev ekleme ve kalıcılık akışı (Bölüm 5–8) |
| Beklenen / gerçekleşen | İki görev eklendikten sonra `Yapılacak` sütununda 2 kart bekleniyordu; 1 kart oluştu ve sunucu günlüğünde ikinci istek `POST /api/projects/1/tasks 400` döndü. |
| Olası neden | Test kodu, ilk görev isteğinin tamamlanıp metin kutusunu sıfırlamasını beklemeden ikinci görev başlığını doldurdu; ilk yanıt gelince input temizlendi ve ikinci tıklama boş başlık gönderdi. |
| Yapılan düzeltme / karar | Uygulamanın boş başlığı reddetme kuralı (KK-07) doğru çalışıyordu; kabul kriteri değiştirilmedi. Testte ilk görev kartının DOM'da görünmesi beklendikten sonra ikinci görev dolduruldu. |
| Tekrar test sonucu | ☑ Geçti (42/42 passed) |

### Kısa Değerlendirme
BİL4040 dersinde adım adım tasarlanan Proje ve Görev Yönetim Sistemi, katmanlı Flask + SQLite mimarisiyle (`app.py`, `db.py`, `schema.sql`, `validators.py`) eksiksiz biçimde uygulandı. Birim testleri proje adı, kişi e-postası, görev başlığı, Fibonacci iş yükü puanları ve açık iş yükü hesaplama kurallarını hızlıca doğrularken; Flask test client ile izole geçici SQLite veritabanı üzerinde API entegrasyonu ve Bölüm 5'teki Ayşe/Mehmet/Zeynep iş kuralı senaryoları sınandı. Gerçek Chromium tarayıcısında çalışan Playwright testleri ise form doğrulamasını, 3 sütunlu panoda durum geçişiyle açık iş yükünün anlık güncellenmesini ve sayfa yenileme sonrası kalıcılığı uçtan uca kanıtladı.
