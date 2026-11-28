# Auto Video Generator

Aplikasi pembuat video otomatis berbasis AI dari satu topik/prompt, dirancang untuk dioperasikan dengan mudah dari laptop maupun ponsel (PWA responsif).

```
Prompt ➔ Script ➔ Voice-over ➔ Visual ➔ Subtitle ➔ Render ➔ Download
```

---

## 🚀 Fitur

### MVP
- [x] **Fondasi Backend & API** (FastAPI, SQLite, SQLAlchemy 2.0, RQ/Redis)
- [x] **Job Management** (Create, List, Detail, Cancel, Retry)
- [x] **Docker Compose** (API + Redis + Worker)
- [ ] **AI Script Generation** per scene (Phase 2)
- [ ] **Voice-over TTS** otomatis (Phase 2)
- [ ] **Visual Matching** klip/gambar otomatis (Phase 2)
- [ ] **Auto Subtitle** (Phase 2)
- [ ] **FFmpeg Rendering** MP4 9:16, 16:9, 1:1 (Phase 2)
- [ ] **Frontend PWA & Dashboard** (Phase 3)
- [ ] **Auth & Remote Access** (Phase 4)

---

## 🛠️ Tech Stack

- **Backend**: Python 3.11+, FastAPI, SQLAlchemy 2.0, Pydantic v2
- **Job Queue**: Redis + RQ (Redis Queue)
- **Database**: SQLite (lokal & dev), kompatibel PostgreSQL
- **Video Engine**: FFmpeg + MoviePy
- **Container**: Docker & Docker Compose

---

## 📁 Struktur Direktori

```
auto-video-app/
├── SPEC.md               # Spesifikasi lengkap proyek
├── AGENTS.md             # Panduan kerja agent
├── NOTES.md              # Catatan keputusan teknis
├── .env.example          # Contoh variabel lingkungan
├── docker-compose.yml    # Konfigurasi container api, redis, dan worker
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── app/
│   │   ├── main.py       # FastAPI application entrypoint
│   │   ├── api/          # Route handlers (/api/jobs, /health)
│   │   ├── core/         # Konfigurasi database & settings
│   │   ├── models/       # Model SQLAlchemy (Job, Scene)
│   │   ├── schemas/      # Skema validasi Pydantic
│   │   ├── pipeline/     # Stubs script, tts, visuals, subtitle, render
│   │   └── workers/      # RQ queue & worker daemon
│   └── tests/            # Test suite pytest
└── storage/
    ├── assets/           # Footage & background images
    ├── audio/            # File voice-over MP3
    └── output/           # Hasil render video MP4
```

---

## ⚡ Cara Menjalankan

### Opsi 1: Menggunakan Docker Compose (Direkomendasikan)

Pastikan Docker & Docker Compose terinstal:

```bash
# 1. Salin konfigurasi environment
cp .env.example .env

# 2. Jalankan seluruh container (api, redis, worker)
docker compose up --build
```

Setelah berjalan:
- API Docs (Swagger): [http://localhost:8000/docs](http://localhost:8000/docs)
- Health Check: [http://localhost:8000/health](http://localhost:8000/health)

---

### Opsi 2: Menjalankan Secara Lokal (Python Venv)

#### 1. Persiapan Virtual Environment & Dependensi

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

#### 2. Konfigurasi Environment

Kembali ke root project:
```bash
cp .env.example .env
```

#### 3. Menjalankan Server API

```bash
cd backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

#### 4. Menjalankan RQ Worker (Opsional jika Redis aktif)

Jika Redis berjalan lokal (`redis-server`):
```bash
cd backend
python -m app.workers.worker
```

*Catatan: Secara default (`QUEUE_MODE=auto`), jika Redis tidak aktif, API tetap dapat membuat dan mencatat job tanpa crash.*

---

## 🧪 Menjalankan Test

Jalankan test suite menggunakan pytest:

```bash
PYTHONPATH=backend pytest backend/tests -v
```

Hasil test mencakup:
- Validasi skema input `POST /api/jobs`
- Pagination dan filter status pada `GET /api/jobs`
- Detail job `GET /api/jobs/{id}`
- Pembatalan job `POST /api/jobs/{id}/cancel`
- Retry job gagal `POST /api/jobs/{id}/retry`
- Relasi ORM Job dan Scene (cascade delete)
- Mode antrean RQ (auto, redis, disabled)
- Health check `/health`

---

## 📡 API Endpoint Ringkas

| Method | Endpoint | Keterangan |
|---|---|---|
| `GET` | `/health` | Status server dan antrean |
| `POST` | `/api/jobs` | Membuat job video baru |
| `GET` | `/api/jobs` | Mengambil daftar job (paging & filter) |
| `GET` | `/api/jobs/{id}` | Mengambil detail dan progres job |
| `POST` | `/api/jobs/{id}/cancel` | Membatalkan job |
| `POST` | `/api/jobs/{id}/retry` | Menjalankan ulang job yang gagal/dibatalkan |
