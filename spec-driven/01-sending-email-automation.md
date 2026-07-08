# Spec: Sending Email Automation — Kelengkapan IDR

Status: **Terkonfirmasi — siap implementasi.** Satu-satunya item non-blocking yang masih menyusul:
kredensial Microsoft Graph (`TENANT_ID`/`CLIENT_ID`/`CLIENT_SECRET`, lihat Bagian 11.7), yang akan
diisi via `.env` begitu tersedia dari user.
Bahasa implementasi: Python
Channel pengiriman: Microsoft Graph API (`sendMail`)

---

## 1. Latar Belakang & Tujuan

Setiap divisi punya jadwal **IDR Meeting** (tanggal tertentu per bulan). Sebelum/di hari IDR Meeting,
divisi wajib mengirimkan kelengkapan dokumen **MoM (Minutes of Meeting)** dan **Daftar Hadir** untuk
periode performa bulan sebelumnya (`month(idr_meeting) - 1`).

Tujuan automation ini: setiap kali dijalankan, script akan mengecek status kelengkapan tiap divisi dan
mengirim email pengingat/ucapan terima kasih yang sesuai secara otomatis, tanpa entri manual.

## 2. Istilah

| Istilah | Arti |
|---|---|
| IDR Meeting | Rapat rutin bulanan per divisi, tanggalnya disimpan di `idr_meeting` |
| MoM | Minutes of Meeting |
| Daftar Hadir | Attendance list rapat |
| Periode performa | Bulan yang dievaluasi kelengkapannya = `month(idr_meeting) - 1` |
| Status code | Angka 2–5 di workbook divisi yang menentukan isi email |

## 3. Sumber Data

### 3.1 `to_send.json` (master config divisi)

Lokasi: root project. **Harus berupa JSON valid** (bukan Python-literal seperti file saat ini —
lihat Bagian 11.1 untuk migrasi format).

```json
{
  "CSPI": {
    "email": "cspi@example.com",
    "source_file": "C:/path/ke/cspi_data.xlsx",
    "idr_meeting": "14-07-2026"
  },
  "HRGA": {
    "email": "hrga@example.com",
    "source_file": "C:/path/ke/hrga_data.xlsx",
    "idr_meeting": "14-07-2026"
  }
}
```

| Field | Tipe | Keterangan |
|---|---|---|
| key (`CSPI`, `HRGA`, ...) | string | Nama/kode divisi |
| `email` | string | Alamat email tujuan pengiriman untuk divisi tsb |
| `source_file` | string | Path **absolut** ke **Excel workbook** status divisi tsb — diisi manual oleh user, tiap divisi bisa punya lokasi file berbeda |
| `idr_meeting` | string `DD-MM-YYYY` | Tanggal IDR Meeting divisi pada siklus berjalan |

> `source_file` tidak diasumsikan berada di satu folder tertentu — script cukup membuka path persis
> seperti yang tertulis di `to_send.json`, apapun lokasinya.

### 3.2 `source_file` — workbook status per divisi (`.xlsx`)

Dibaca dengan `openpyxl` (atau `pandas.read_excel`). Sheet yang dipakai: **sheet aktif pertama** —
✅ dikonfirmasi, tiap workbook hanya punya 1 sheet.

- **Row 1 (header)**: kolom-kolom mewakili bulan, ditulis sebagai **singkatan 3-huruf Bahasa Inggris**:
  `Jan, Feb, Mar, Apr, May, Jun, Jul, Aug, Sep, Oct, Nov, Dec`. ✅ dikonfirmasi.
- **Row 2**: kode status (integer) untuk kolom bulan yang sesuai.

Contoh ilustrasi:

| Jan | Feb | Mar | ... | Jul | ... | Dec |
|---|---|---|---|---|---|---|
| 5 | 2 | 4 | ... | **3** | ... | 5 |

Jika `today` ada di bulan Juli, script menghitung singkatan bulan berjalan (`"Jul"`), mencari kolom
dengan header tsb (pencocokan **case-insensitive**), lalu membaca value di row 2 kolom tsb → didapat
status code (mis. `3`).

> Catatan: header tidak menyertakan tahun. ✅ dikonfirmasi: script **tidak perlu logic khusus per-tahun**
> — cukup baca apa adanya value row 2 di kolom bulan yang cocok, setiap kali dijalankan (Task Scheduler
> jalan tiap hari, jadi selalu membaca kondisi workbook terbaru).

## 4. Alur Proses (Business Logic)

Untuk setiap divisi di `to_send.json`:

1. Parse `idr_meeting` (`DD-MM-YYYY`) dan ambil `today` (tanggal berjalan, timezone Asia/Jakarta).
2. **`today < idr_meeting`** → belum waktunya, **tidak kirim email**, log `skipped: before meeting date`.
3. **`today >= idr_meeting` DAN `month(today) == month(idr_meeting)`**:
   1. Buka workbook dari `source_file`.
   2. Cari kolom di header (row 1) yang value-nya cocok dengan singkatan bulan berjalan (mis. `"Jul"`
      untuk Juli), case-insensitive.
      - Tidak ketemu → log warning `header bulan tidak ditemukan`, **skip, tidak kirim email**.
   3. Ambil value row 2 di kolom tsb → `status_code`.
   4. Mapping `status_code` → template email (lihat Bagian 6):
      - `2` → Reminder: belum kirim MoM & Daftar Hadir
      - `3` → Reminder: baru kirim salah satu (MoM **atau** Daftar Hadir)
      - `4` → Terima kasih, tapi tidak tepat di hari-H
      - `5` → Terima kasih, tepat waktu di hari-H
      - Selain 2–5 (kosong, `1`, dll.) → **skip, tidak kirim email** (dianggap tidak perlu aksi)
   5. Cek **sent-log** (lihat Bagian 5) — jika untuk `(divisi, tanggal-hari-ini)` sudah pernah terkirim,
      **skip** (mencegah duplikat saat script dijalankan berkali-kali sehari).
   6. Render template → kirim via Microsoft Graph → jika sukses, catat ke sent-log.
4. **`today >= idr_meeting` DAN `month(today) != month(idr_meeting)`** (sudah lewat bulan meeting) →
   **di luar scope, tidak ada aksi** (lihat Bagian 12).

Setiap divisi diproses independen — kegagalan satu divisi (file rusak, Graph error, dll.) **tidak**
menghentikan proses divisi lain.

## 5. Pencegahan Duplikat (Idempotency)

- File log terpisah, mis. `logs/sent_log.json`, berisi array/record `{divisi, tanggal, status_code, timestamp_kirim}`.
- Sebelum kirim, cek apakah sudah ada record dengan `(divisi, tanggal_hari_ini)`. Jika ada → skip.
- Sengaja key-nya **tidak** menyertakan `status_code`, supaya kalau workbook berubah status di hari yang
  sama, tetap tidak double-kirim (asumsi: 1 divisi maksimum 1 email per hari). *(bisa diubah jika perlu
  re-send saat status berubah — tandai di Bagian 11 jika ini salah asumsi)*

## 6. Template Email (Bahasa Indonesia)

- **From**: `management.development@triputraenergi.com` ✅ dikonfirmasi
- **To**: `email` divisi (dari `to_send.json`)
- **CC**: `muhammad.fajar@triputraenergi.com` ✅ dikonfirmasi (berlaku untuk semua divisi/status)

Semua template pakai placeholder: `{divisi}`, `{periode_performa}` (nama bulan, mis. "Juni 2026"),
`{tanggal_idr_meeting}`.

| Status | Subject (draft) | Isi singkat (draft) |
|---|---|---|
| 2 | `Reminder: Kelengkapan IDR {divisi} — Periode {periode_performa}` | Mengingatkan bahwa MoM **dan** Daftar Hadir untuk periode performa {periode_performa} **belum** dikirimkan. |
| 3 | `Reminder: Kelengkapan IDR {divisi} — Periode {periode_performa}` | Mengingatkan bahwa baru **salah satu** dari MoM **atau** Daftar Hadir untuk periode performa {periode_performa} yang dikirimkan; satu lagi masih ditunggu. |
| 4 | `Terima Kasih — Kelengkapan IDR {divisi} - Periode{periode_performa}` | Ucapan terima kasih atas kelengkapan yang sudah dikirim, namun mengingatkan bahwa pengiriman **tidak tepat** di hari-H ({tanggal_idr_meeting}). |
| 5 | `Terima Kasih — Kelengkapan IDR {divisi} - Periode{periode-performa}` | Ucapan terima kasih karena kelengkapan dikirim **tepat waktu** di hari-H IDR Meeting ({tanggal_idr_meeting}). |

> ✅ dikonfirmasi: pakai draft di atas dulu untuk v1. User akan lihat hasil kirim yang sebenarnya lalu
> minta revisi wording kalau perlu — jadi `email_templates.py` akan ditulis supaya teks-nya gampang
> diedit belakangan (bukan hard-coded tersebar di banyak tempat).

## 7. Integrasi Microsoft Graph

- **Auth**: App-only / Client Credentials via `msal` (`ConfidentialClientApplication`), permission
  aplikasi **`Mail.Send`** (butuh admin consent di Azure AD).
- **Kredensial** (via environment variable / `.env`, tidak di-commit):
  - `TENANT_ID`, `CLIENT_ID`, `CLIENT_SECRET` — **menyusul dari user** (Azure AD App Registration),
    belum tersedia saat ini. Kode akan dibuat menerima ini via `.env` sehingga tinggal diisi begitu
    kredensial ada, tanpa perlu ubah kode.
  - `SENDER_UPN` = `management.development@triputraenergi.com` ✅ dikonfirmasi.
- **Endpoint**: `POST https://graph.microsoft.com/v1.0/users/{SENDER_UPN}/sendMail`
- **Recipient**: `toRecipients` = `email` divisi, `ccRecipients` = `muhammad.fajar@triputraenergi.com`.
- **Library**: `requests` + `msal` (tanpa SDK berat, cukup 2 dependency inti untuk bagian Graph).

## 8. Struktur Project (usulan)

```
Kelengkapan IDR/
├── spec-driven/
│   └── 01-sending-email-automation.md
├── to_send.json                # master config (JSON valid), source_file berisi path absolut ke workbook
├── src/
│   ├── main.py                 # entry point
│   ├── config_loader.py        # baca & validasi to_send.json
│   ├── workbook_reader.py      # baca header/row2 dari source_file
│   ├── status_evaluator.py     # logic today vs idr_meeting + mapping status_code
│   ├── email_templates.py      # render subject/body per status_code
│   ├── graph_client.py         # auth msal + kirim via Graph sendMail
│   └── sent_log.py             # baca/tulis logs/sent_log.json, cek duplikat
├── logs/
│   ├── sent_log.json
│   └── app.log
├── tests/
│   └── ...
├── .env.example
├── requirements.txt
└── README.md
```

## 9. Scheduling

✅ dikonfirmasi: dijalankan via **Windows Task Scheduler, 1x trigger per hari**. Mekanisme
duplikat-prevention di Bagian 5 tetap dipertahankan sebagai safety-net (mis. kalau script dijalankan
manual ulang di hari yang sama untuk testing/troubleshooting, tidak akan double-kirim).

## 10. Error Handling & Logging

- Python `logging` module → console + rotating file `logs/app.log`.
- Try/except per divisi di loop utama: 1 divisi gagal (file tidak ada, workbook corrupt, Graph API
  error) di-log sebagai error dan lanjut ke divisi berikutnya — **tidak** menghentikan seluruh run.
- Graph API error (401/403/429/5xx) di-log dengan detail response; **tidak** ada auto-retry otomatis
  di v1 (bisa ditambahkan kalau diperlukan).

## 11. Keputusan & Asumsi (Terkonfirmasi)

1. **Format `to_send.json`** → ✅ JSON valid (bukan Python-literal). File saat ini perlu dimigrasi
   (hapus prefix `email_receiver =`, quote semua key/value dengan benar).
2. **Nama sheet di workbook** → ✅ sheet aktif pertama (tiap workbook cuma punya 1 sheet).
3. **Format header row 1** → ✅ singkatan bulan `Jan, Feb, Mar, ..., Dec` (tanpa tahun).
4. **Row 2 & tahun** → ✅ tidak perlu logic khusus per-tahun; script baca apa adanya value row 2 tiap
   kali jalan (harian via Task Scheduler).
5. **Sent-log key** — 1 email/divisi/hari sebagai safety-net (Bagian 5), karena Task Scheduler cuma
   trigger 1x/hari (Bagian 9).
6. **Wording email** → ✅ pakai draft di Bagian 6 untuk v1, akan direvisi setelah user lihat hasil kirim
   sebenarnya.
7. **Sender mailbox (`SENDER_UPN`)** → ✅ `management.development@triputraenergi.com`.
   `TENANT_ID`/`CLIENT_ID`/`CLIENT_SECRET` **menyusul dari user** — satu-satunya item non-blocking,
   dipakai via `.env` dan tinggal diisi begitu tersedia (implementasi tetap jalan penuh tanpa ini
   sampai tahap pengiriman sungguhan).
8. **Jadwal eksekusi** → ✅ Windows Task Scheduler, 1x per hari.
9. **CC** → ✅ `muhammad.fajar@triputraenergi.com` untuk semua email.
10. **Attachment** → ✅ tidak perlu.
11. **Path `source_file`** → ✅ path **absolut**, diisi manual oleh user per divisi di `to_send.json`
    (tidak harus 1 folder yang sama).

## 12. Out of Scope (v1)

- Mengirim email setelah bulan `idr_meeting` berlalu (`month(today) > month(idr_meeting)`).
- Auto-update status di workbook setelah email terkirim (proses update workbook di luar automation ini).
- Retry otomatis untuk Graph API failure.
- Attachment di email.

## 13. Rencana Testing

- Unit test per modul (`pytest`): parsing config, logic tanggal (`today` vs `idr_meeting`), mapping
  `status_code` → template, dan cek duplikat sent-log.
- Mode `--dry-run`: render email (subject+body) dan tampilkan/log tanpa benar-benar memanggil Graph API
  — untuk verifikasi wording & logic sebelum live run.
- Fixture workbook sample untuk tiap `status_code` (2, 3, 4, 5, dan nilai invalid) + kasus header bulan
  tidak ditemukan.

---

**Next step**: spec di-lock, implementasi Python + Microsoft Graph dimulai mengikuti struktur di
Bagian 8. Pengiriman sungguhan (live send) menunggu kredensial Graph (11.7) — sebelum itu bisa
divalidasi lewat mode `--dry-run` (Bagian 13).
