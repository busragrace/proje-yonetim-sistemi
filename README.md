# BİL4040 — Proje ve Görev Yönetim Sistemi

Yapay Zeka Destekli Yazılım Geliştirme (BİL4040) dersi kapsamında **Python Flask**, **SQLite**, **HTML/CSS/JavaScript**, **pytest** ve **Playwright** kullanılarak geliştirilen katmanlı proje ve görev yönetim uygulaması.

## Özellikler

- **Proje Yönetimi:** Proje oluşturma (boşluk temizliği + 1–100 karakter doğrulama) ve listeleme (`GET/POST /api/projects`).
- **Kişi Yönetimi:** Kişi adı ve zorunlu benzersiz e-posta ile kişi kaydetme ve listeleme (`GET/POST /api/people`).
- **Proje Üyelikleri:** Kayıtlı kişileri projelere üye olarak ekleme; aynı kişinin aynı projeye ikinci kez eklenmesi engellenir (`GET/POST /api/projects/<id>/members`).
- **Görevler ve 3 Sütunlu Pano:** Görev başlığı (1–150 karakter), önem düzeyi (`Düşük`, `Orta`, `Yüksek`), göreli iş yükü puanı (`1, 2, 3, 5, 8, 13`) ve yalnızca ilgili projenin üyelerine atama (`GET/POST /api/projects/<id>/tasks`, `PATCH /api/tasks/<id>`).
- **Açık İş Yükü Özeti:** Seçili projede kişi bazında ve atanmamış görevler için yalnızca tamamlanmamış görevlerin puan toplamı (`GET /api/projects/<id>/workload`).
- **3 Katmanlı Otomatik Testler (42/42):**
  - `tests/test_unit.py`: Saf Python birim testleri (26 test)
  - `tests/test_api.py`: İzole geçici SQLite veritabanıyla Flask API/entegrasyon testleri (11 test)
  - `tests/test_ui.py`: Playwright ile gerçek Chromium tarayıcı testleri (5 test)

## Kurulum ve Çalıştırma (Windows PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m playwright install chromium
```

### Uygulamayı Başlatma

```powershell
python app.py
```

Tarayıcıda `http://127.0.0.1:5000` adresini açın.

### Testleri Çalıştırma

```powershell
# Birim testleri
python -m pytest tests/test_unit.py -v

# Flask API / entegrasyon testleri
python -m pytest tests/test_api.py -v

# Playwright tarayıcı testleri (Chromium penceresini açarak)
python -m pytest tests/test_ui.py --headed -v
```

## Proje Yapısı

```text
proje-yonetim-lab/
├── app.py              # Flask uygulaması ve API uç noktaları
├── db.py               # SQLite bağlantısı ve veri erişim fonksiyonları
├── schema.sql          # Veritabanı tabloları ve kısıtları
├── validators.py       # İş kuralları, doğrulamalar ve açık iş yükü hesaplama
├── requirements.txt    # Python bağımlılıkları
├── pytest.ini          # pytest yapılandırması
├── RAPOR.md / RAPOR.pdf
├── templates/
│   └── index.html
├── static/
│   ├── style.css
│   └── app.js
└── tests/
    ├── conftest.py
    ├── test_unit.py
    ├── test_api.py
    └── test_ui.py
```
