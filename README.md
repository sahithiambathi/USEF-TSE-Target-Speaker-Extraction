# USEF-TSE: Target Speaker Extraction Web Application
## SANADA Fine-Tuned — Stage C Production Release

A full-stack web application for demonstrating **Universal Speaker Embedding Free Target Speaker Extraction (USEF-TSE)** using a USEF-TFGridNet model fine-tuned on the SANADA dataset.

Users upload a multi-speaker audio mixture and a short reference recording of the target speaker, extract the target speaker's voice, listen to the result, and download the extracted audio.

**Based on the research paper:**
USEF-TSE: Universal Speaker Embedding Free Target Speaker Extraction by Z. Bang et al.
[arXiv:2409.02615](https://arxiv.org/abs/2409.02615)

---

## 🧠 Model: USEF-TFGridNet (Stage C, SANADA Fine-Tuned)

The pretrained USEF-TFGridNet was fine-tuned on the **SANADA dataset** using a 3-stage curriculum:

| Stage | Mix Type | Epochs | Best Val SI-SNRi |
|---|---|---|---|
| Stage A | 2-speaker | 10 | 17.49 dB |
| Stage B | 4-speaker | 5 | 14.15 dB |
| **Stage C** | **2+4+9-speaker** | **3** | **12.56 dB** |

**Production checkpoint:** `backend/checkpoints/best_stage_c_sanada.pt`
- SHA-256: `C184FE04C7C1FEC9C5B1FA00D405365AEEEABFA253EE9B926874E6D000F2A7D6`
- Epoch: 3 | Val SI-SNRi: 12.56 dB | Parameters: 15,641,885

**Full evaluation (1,500 test extractions, 0 failures):**
- Mean SI-SNRi: **11.68 dB** (vs baseline 1.71 dB, improvement: **+9.97 dB**)
- 2-speaker: 13.97 dB | 4-speaker: 14.35 dB | 9-speaker: 9.99 dB

See [`docs/STAGE_C_CHECKPOINT.md`](docs/STAGE_C_CHECKPOINT.md),
[`docs/TRAINING_STAGES.md`](docs/TRAINING_STAGES.md), and
[`docs/EVALUATION_RESULTS.md`](docs/EVALUATION_RESULTS.md) for full details.

---

## 🚀 Quick Start

### Prerequisites

- Python 3.10+
- PyTorch 2.0+
- Node.js 18+ and npm

### 1. Install Python dependencies

```bash
cd backend
pip install -r requirements.txt
```

### 2. Install Frontend dependencies (on a fresh clone)

```bash
cd frontend && npm install
cd ../frontend-user && npm install
cd ../frontend-user-mobile && npm install
```

### 3. Verify checkpoints are present

```text
backend/checkpoints/best_stage_c_sanada.pt           ← Stage C production model (~179 MB)
backend/checkpoints/usef_tfgridnet_wsj02mix.pth.tar  ← Baseline pretrained (preserved fallback)
```

*(Checkpoints are excluded from Git by `.gitignore` and must be placed in `backend/checkpoints/` locally.)*

### 4. Run an application

All three interfaces share the same FastAPI backend on `http://127.0.0.1:8000` (run one launcher at a time):

**Main research/demo interface (port 5173):**
```bash
python run_app.py
```

**Desktop user interface (port 5174):**
```bash
python run_app_user.py
```

**Mobile PWA interface (port 5175, LAN accessible):**
```bash
python run_app_user_mobile.py
```

Each launcher starts the backend and frontend together.
Press **Ctrl+C** to stop both.

---

## 🖥️ Application Interfaces

### 1. Main Research/Demo — `frontend/` (port 5173)

- Full feature set: audio upload, demo samples, model status panel, extraction process visualisation, waveform display
- Shows `InsideExtractionProcess` diagram with timing breakdown
- Includes `AboutResearchSection` with USEF-TSE paper details

### 2. Desktop User — `frontend-user/` (port 5174)

- Clean, focused interface for end users
- Mixture upload + reference upload → extraction → playback + download
- No technical metadata panels

### 3. Mobile PWA — `frontend-user-mobile/` (port 5175)

- Fully responsive mobile-first layout (`host: true` in `vite.config.js`)
- LAN accessible from phones on the same Wi-Fi network
- Installable as a Progressive Web App (PWA) via Chrome → "Add to Home screen"

---

## ⚙️ Backend Configuration

The backend (`backend/app.py` + `backend/inference.py`) is a FastAPI server on port `8000`. All three Vite frontends proxy `/api/*` requests to `http://127.0.0.1:8000`.

### Checkpoint priority order

1. `USEF_CHECKPOINT` environment variable (explicit override)
2. `backend/checkpoints/best_stage_c_sanada.pt` ← **default (Stage C, production)**
3. `backend/checkpoints/usef_tfgridnet_wsj02mix.pth.tar` ← fallback (pretrained baseline)

To use the pretrained baseline for comparison (PowerShell):
```powershell
$env:USEF_CHECKPOINT = "checkpoints\usef_tfgridnet_wsj02mix.pth.tar"
python app.py
```

See `backend/.env.example` for more details.

### API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health`, `/api/health` | Fast health check; returns `model_status` |
| GET | `/api/status` | Full model status, name, device, and sample rate |
| GET | `/api/samples` | Lists bundled demo sample files |
| GET | `/api/samples/{filename}` | Serves a demo sample WAV |
| POST | `/api/extract` | Runs extraction; accepts `mixed_audio` + `reference_audio` |
| GET | `/api/audio/{filename}` | Retrieves extracted output WAV |

Interactive docs: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

---

## 📁 Directory Structure

```text
USEF-TSE-Target-Speaker-Extraction/
├── backend/
│   ├── app.py                     ← FastAPI server (port 8000)
│   ├── inference.py               ← USEFExtractor engine
│   ├── requirements.txt           ← Python dependencies
│   ├── .env.example               ← Checkpoint override examples
│   ├── checkpoints/               ← Model weights (gitignored)
│   │   ├── best_stage_c_sanada.pt          ← Stage C (production)
│   │   └── usef_tfgridnet_wsj02mix.pth.tar ← Baseline (preserved)
│   ├── samples/                   ← Demo audio files
│   └── temp/                      ← Extracted output files (auto-cleaned)
├── frontend/                      ← Research/demo UI (port 5173)
├── frontend-user/                 ← Desktop user UI (port 5174)
├── frontend-user-mobile/          ← Mobile PWA (port 5175)
├── original-USEF-TSE/             ← Original model architecture (unmodified)
├── docs/                          ← Checkpoint, training, evaluation docs & reports/
├── experiments/                   ← Stage A/B/C logs & stage_c_interferer_ablation/
├── outputs/                       ← 1,500-sample evaluation CSVs/JSONs & figures
├── notebooks/                     ← SANADA_TSE_Training.ipynb
├── training_archive/              ← Consolidated Stage A/B/C checkpoints & backups (gitignored)
├── run_app.py                     ← Launcher: backend + frontend
├── run_app_user.py                ← Launcher: backend + frontend-user
└── run_app_user_mobile.py         ← Launcher: backend + frontend-user-mobile
```

---

## 🔊 Audio Pipeline

1. User uploads mixture and target speaker reference audio (`.wav`, `.mp3`, `.flac`, `.ogg`, `.m4a`).
2. Backend (`backend/inference.py`) converts audio to mono and resamples to **8,000 Hz** (`TARGET_SR`) using bandlimited sinc interpolation (`torchaudio.transforms.Resample(..., resampling_method="sinc_interp_hann")`).
3. Energy-based Voice Activity Detection (`apply_energy_vad`) strips silent frames from the target reference enrollment audio.
4. USEF-TFGridNet executes target speaker extraction in the **8,000 Hz** STFT domain (`n_fft=128`, `hop_length=64`).
5. The extracted waveform is resampled to **16,000 Hz** (`OUTPUT_SR`) via `sinc_interp_hann`, aligned to the original mixture duration, peak-protected if above `0.99`, and saved as a 16-bit PCM WAV.

---

## 📊 Evaluation Results Summary

| Condition | Samples | Baseline SI-SNRi | Stage C SI-SNRi | Gain |
|---|---|---|---|---|
| 2-speaker | 200 | 2.17 dB | **13.97 dB** | **+11.80 dB** |
| 4-speaker | 400 | 3.55 dB | **14.35 dB** | **+10.80 dB** |
| 9-speaker | 900 | 0.79 dB | **9.99 dB** | **+9.20 dB** |
| **Overall** | **1,500** | **1.71 dB** | **11.68 dB** | **+9.97 dB** |

Full results: `outputs/evaluation_results/full_evaluation_results.csv`

---

## 📚 Documentation

| Document | Description |
|---|---|
| [`docs/STAGE_C_CHECKPOINT.md`](docs/STAGE_C_CHECKPOINT.md) | Checkpoint SHA-256, epoch, metrics, key format, load verification |
| [`docs/TRAINING_STAGES.md`](docs/TRAINING_STAGES.md) | Stage A/B/C epochs, learning rates, per-epoch metrics |
| [`docs/EVALUATION_RESULTS.md`](docs/EVALUATION_RESULTS.md) | Evaluation methodology, 1,500-sample statistics, provenance |
| [`docs/architecture.jpeg`](docs/architecture.jpeg) | USEF-TFGridNet model architecture diagram |

---

## 🔗 References

- **Paper:** [USEF-TSE: Universal Speaker Embedding Free Target Speaker Extraction](https://arxiv.org/abs/2409.02615)
- **Original code:** [ZBang/USEF-TSE](https://github.com/ZBang/USEF-TSE)
- **Pretrained weights:** [ZBang/USEF-TSE on Hugging Face](https://huggingface.co/ZBang/USEF-TSE)
