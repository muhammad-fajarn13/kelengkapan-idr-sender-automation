# Sending Email Automation — Kelengkapan IDR

Spec lengkap: [spec-driven/01-sending-email-automation.md](spec-driven/01-sending-email-automation.md)

## Setup

```powershell
python -m venv .venv
./.venv/Scripts/pip install -r requirements.txt
copy .env.example .env
# lalu isi TENANT_ID, CLIENT_ID, CLIENT_SECRET di .env (SENDER_UPN & CC_EMAIL sudah ada default)
```

Isi `to_send.json` per divisi: `email` tujuan, `source_file` (path **absolut** ke workbook `.xlsx`
divisi tsb, 1 sheet, header row 1 = `Jan..Dec`, row 2 = status code), dan `idr_meeting` (`DD-MM-YYYY`).

## Menjalankan

```powershell
# cek dulu tanpa kirim email sungguhan (aman, tidak butuh .env terisi)
./.venv/Scripts/python -m src.main --dry-run

# kirim sungguhan (butuh .env terisi lengkap)
./.venv/Scripts/python -m src.main
```

Testing pakai data contoh (tanpa menyentuh `to_send.json` asli):

```powershell
./.venv/Scripts/python scripts/generate_sample_fixtures.py
./.venv/Scripts/python -m src.main --dry-run --config tests/fixtures/sample_to_send.json --today 2026-07-08
```

Unit test:

```powershell
./.venv/Scripts/python -m pytest -q
```

## Windows Task Scheduler

- Program/script: `<project>\.venv\Scripts\python.exe`
- Arguments: `-m src.main`
- Start in: `<project>` (root project, wajib supaya `-m src.main` dan path relatif `.env`/`to_send.json` ketemu)
- Trigger: harian, 1x sehari (lihat spec 11.8)

Log ada di `logs/app.log` (rotating) dan status kirim per hari di `logs/sent_log.json` (mencegah
kirim dobel kalau task dijalankan ulang manual di hari yang sama).

## Yang masih perlu diisi

- `.env`: `TENANT_ID`, `CLIENT_ID`, `CLIENT_SECRET` dari Azure AD App Registration (permission
  `Mail.Send`, app-only/client credentials, admin consent) — lihat spec bagian 7 & 11.7.
- Wording email final di [src/email_templates.py](src/email_templates.py) masih draft v1 — revisi
  setelah melihat hasil kirim sebenarnya.
