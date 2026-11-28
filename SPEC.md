# Auto Video Generator — Project Spec

Dokumen ini dipakai sebagai brief utama untuk agent di Google Antigravity.

## 1. Tujuan

Aplikasi yang bisa generate video otomatis dari satu input (topik/prompt) dan dikontrol dari laptop maupun HP lewat browser (PWA responsif).

Alur singkat:

`Prompt → Script → Voice-over → Visual → Subtitle → Render → Download/Upload`

## 2. Fitur Utama

### MVP

- [ ] Input topik, durasi, bahasa, gaya (edukasi, motivasi, promosi, dll.)
- [ ] Auto generate script per scene
- [ ] Auto generate voice-over (TTS)
- [ ] Auto cari/generate visual per scene (stock footage atau gambar AI)
- [ ] Auto subtitle
- [ ] Render ke MP4 (9:16, 16:9, 1:1)
- [ ] Dashboard: status job, progress, preview, download
- [ ] Bisa diakses dari laptop dan HP

### Nanti (Phase 2+)

- [ ] Edit script/scene sebelum render
- [ ] Musik latar otomatis
- [ ] Template & brand kit (logo, warna, font)
- [ ] Jadwal generate (batch / cron)
- [ ] Auto upload ke YouTube / TikTok / IG
- [ ] Notifikasi saat video selesai (Telegram / WhatsApp / push)

## 3. Tech Stack (rekomendasi)

| Layer | Pilihan |
|---|---|
| Backend API | Python 3.11+ + FastAPI |
| Job queue | Celery + Redis (atau RQ biar simpel) |
| Video engine | FFmpeg + MoviePy |
| LLM (script) | Claude / Gemini via API |
| TTS | Edge-TTS (gratis), ElevenLabs, atau Google TTS |
| Visual | Pexels/Pixabay API (stock) atau image generation API |
| Subtitle | Whisper (timestamp akurat) atau dari script langsung |
| Database | SQLite (MVP) → PostgreSQL |
| Frontend | Next.js / React + Tailwind, dibuat PWA |
| Storage | Folder lokal /storage → S3/R2 nanti |
| Akses remote | Tailscale atau Cloudflare Tunnel |

## 4. Arsitektur

```
 [Laptop / HP browser]
          │  (HTTPS via Tailscale / Cloudflare Tunnel)
          ▼
   [Frontend PWA]  ──REST/WebSocket──▶  [FastAPI]
                                           │
                                 ┌─────────┴─────────┐
                                 ▼                   ▼
                            [Database]          [Redis Queue]
                                                     │
                                                     ▼
                                              [Worker Pipeline]
                                     script → tts → visual → subtitle → render
                                                     │
                                                     ▼
                                               [/storage/*.mp4]
```

## 5. Struktur Folder

```
auto-video-app/
├── SPEC.md
├── AGENTS.md
├── .env.example
├── docker-compose.yml
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── api/            # routes: jobs, videos, auth
│   │   ├── core/           # config, security
│   │   ├── models/         # DB models
│   │   ├── pipeline/
│   │   │   ├── script.py   # LLM → scenes
│   │   │   ├── tts.py      # voice-over
│   │   │   ├── visuals.py  # footage / image
│   │   │   ├── subtitle.py
│   │   │   └── render.py   # FFmpeg assemble
│   │   └── workers/        # task queue
│   └── tests/
├── frontend/
│   ├── app/                # pages: dashboard, new, job/[id]
│   ├── components/
│   └── public/manifest.json  # PWA
└── storage/
    ├── assets/
    ├── audio/
    └── output/
```

## 6. Data Model

### Job

| Field | Tipe |
|---|---|
| id | uuid |
| topic | text |
| style | string |
| language | string |
| duration_sec | int |
| aspect_ratio | 9:16 / 16:9 / 1:1 |
| status | queued / scripting / voicing / visuals / rendering / done / failed |
| progress | int (0–100) |
| output_path | string |
| error | text (nullable) |
| created_at | datetime |

### Scene

| Field | Tipe |
|---|---|
| id | uuid |
| job_id | fk |
| order | int |
| narration | text |
| visual_query | text |
| audio_path | string |
| clip_path | string |

## 7. API Endpoint

| Method | Endpoint | Fungsi |
|---|---|---|
| POST | /api/jobs | Buat job video baru |
| GET | /api/jobs | List semua job |
| GET | /api/jobs/{id} | Detail + progress |
| POST | /api/jobs/{id}/cancel | Batalkan job |
| POST | /api/jobs/{id}/retry | Ulangi job gagal |
| GET | /api/videos/{id}/download | Download MP4 |
| WS | /ws/jobs/{id} | Progress real-time |
| POST | /api/auth/login | Login |

Contoh request:

```json
{
  "topic": "5 kebiasaan pagi orang sukses",
  "style": "motivasi",
  "language": "id",
  "duration_sec": 60,
  "aspect_ratio": "9:16"
}
```

## 8. Pipeline Detail

1. **Script** — LLM menghasilkan JSON berisi 5–10 scene (`narration`, `visual_query`).
2. **Voice-over** — TTS per scene → simpan `.mp3`, ukur durasi.
3. **Visual** — Ambil klip/gambar sesuai `visual_query`, potong sesuai durasi audio.
4. **Subtitle** — Buat `.srt` dari narasi + timestamp.
5. **Render** — FFmpeg gabungkan video + audio + subtitle + musik → `output.mp4`.
6. **Selesai** — Update status, kirim notifikasi.

Tiap tahap harus: bisa di-retry, menyimpan hasil antara, dan mengupdate progress.

## 9. UI / UX (Mobile-first)

- Dashboard — daftar video + badge status
- Buat Video — form sederhana, tombol besar, nyaman di HP
- Detail Job — progress bar real-time, preview video, tombol download/share
- Settings — API key, voice default, brand kit
- Dark mode, install-able sebagai PWA ("Add to Home Screen")

## 10. Kontrol dari HP / Laptop

1. Jalankan backend di laptop/PC/VPS.
2. Install Tailscale di laptop dan HP (satu akun) → akses lewat IP/hostname privat, atau pakai Cloudflare Tunnel untuk domain publik.
3. Buka URL di browser HP → Add to Home Screen.
4. Proteksi dengan login + token (JWT).

## 11. Keamanan

- API key hanya di `.env`, jangan di-commit
- Auth wajib untuk semua endpoint
- Rate limit pada `POST /api/jobs`
- Validasi input (panjang, karakter)
- CORS hanya untuk domain frontend sendiri

## 12. Roadmap Eksekusi (untuk agent Antigravity)

### Phase 1 — Fondasi

- [x] Setup repo, FastAPI, SQLite, struktur folder
- [x] Endpoint `POST /api/jobs` & `GET /api/jobs`
- [x] Docker Compose (api + redis + worker)

### Phase 2 — Pipeline

- [x] Implement `script.py` → `tts.py` → `visuals.py` → `subtitle.py` → `render.py`
- [x] Test end-to-end lewat CLI: `python -m app.pipeline.run "topik"`

### Phase 3 — Frontend

- Dashboard, form buat video, halaman detail
- WebSocket progress
- PWA manifest + service worker

### Phase 4 — Remote & Keamanan

- Auth JWT
- Setup Tailscale / Cloudflare Tunnel
- Test dari HP

### Phase 5 — Polish

- Template, musik, retry, notifikasi, auto-upload

## 13. Definition of Done (MVP)

- [ ] Dari HP, input topik → 1–5 menit kemudian dapat MP4 siap tonton
- [ ] Progress terlihat real-time
- [ ] Job gagal bisa di-retry tanpa mulai dari nol
- [ ] Semua secret ada di `.env`
- [ ] README berisi cara install & jalankan
