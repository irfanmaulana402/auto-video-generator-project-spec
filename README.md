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
- [x] **AI Script Generation** per scene (Gemini 1.5 Flash + fallback generator)
- [x] **Voice-over TTS** otomatis (Edge-TTS neural voiceover: `id-ID-GadisNeural`, `en-US-JennyNeural`)
- [x] **Visual Matching & Synthesis** (Pexels video footage + generator grafis responsif 9:16, 16:9, 1:1)
- [x] **Auto Subtitle** (.srt otomatis dengan timestamp presisi milidetik)
- [x] **FFmpeg Rendering** (Perakitan multi-scene MP4 + subtitle burning)
- [ ] **Frontend PWA & Dashboard** (Phase 3)
- [ ] **Auth & Remote Access** (Phase 4)

---

## 🛠️ Tech Stack

- **Backend**: Python 3.11+, FastAPI, SQLAlchemy 2.0, Pydantic v2
- **Job Queue**: Redis + RQ (Redis Queue)
- **Database**: SQLite (lokal & dev), kompatibel PostgreSQL
- **Video Engine**: FFmpeg (static build via `imageio-ffmpeg` & system ffmpeg)
- **Voiceover TTS**: Edge-TTS (Microsoft Neural Voices)
- **LLM & Visuals**: Google Gemini API & Pexels Video API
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
│   │   ├── pipeline/     # Engine: script, tts, visuals, subtitle, render, run
│   │   └── workers/      # RQ queue & worker daemon
│   └── tests/            # Test suite pytest
└── storage/
    ├── assets/           # Footage & background clips
    ├── audio/            # File voice-over MP3 per scene
    └── output/           # Subtitle (.srt) & hasil render video final (.mp4)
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

## 🎬 Menjalankan Pipeline Lewat CLI

Anda dapat menjalankan proses pembuatan video langsung dari terminal tanpa perlu menjalankan server web:

```bash
# Menghasilkan video baru dari topik teks:
PYTHONPATH=backend python -m app.pipeline.run "5 Kebiasaan Pagi Orang Sukses"

# Menjalankan atau mengulang job yang sudah ada berdasarkan Job ID:
PYTHONPATH=backend python -m app.pipeline.run "<JOB_UUID>"
```

Hasil video MP4 akan tersimpan di `storage/output/<job_id>.mp4`.

---

## 🧪 Menjalankan Test

Jalankan test suite menggunakan pytest:

```bash
PYTHONPATH=backend pytest backend/tests -v
```

Hasil test mencakup 29 unit & integration test:
- API endpoints: input validation, listing, pagination, detail, cancel, retry
- Database models: cascade deletion, constraints
- Script generation: fallback templates & duration scaling
- TTS: neural voice mapping, Edge-TTS audio, synthetic fallback
- Visuals: aspect ratios (9:16, 16:9, 1:1), dynamic frame synthesis
- Subtitles: SRT format & millisecond timestamp formatting
- Video rendering: FFmpeg assembly & subtitle burning
- Queue & Worker: auto, redis, dan disabled modes
- Pipeline end-to-end: CLI & queue orchestration
