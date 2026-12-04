# USEF-TSE: Target Speaker Extraction Web Application

**SANADA Fine-Tuned — Stage C Production Release**

A web application for **Universal Speaker Embedding Free Target Speaker Extraction (USEF-TSE)**. It allows users to upload a mixed audio recording and a reference recording of the target speaker, then extract the target speaker's voice from the mixture.

The project is based on the research paper:

**USEF-TSE: Universal Speaker Embedding Free Target Speaker Extraction**  
[Research Paper — arXiv:2409.02615](https://arxiv.org/abs/2409.02615)

---

## 1. Project Overview

The application provides three interfaces connected to a shared FastAPI backend:

| Interface | Folder | Launcher | Port |
|---|---|---|---:|
| Developer / Research | `frontend/` | `run_app.py` | 5173 |
| Desktop User | `frontend-user/` | `run_app_user.py` | 5174 |
| Mobile User | `frontend-user-mobile/` | `run_app_user_mobile.py` | 5175 |

All three interfaces communicate with the backend running on port `8000`.

**Important:** Run one launcher at a time because each launcher starts the shared backend on port `8000`.

### Main Features

- Upload a mixed audio recording.
- Upload a reference recording containing the target speaker.
- Extract the target speaker's voice from the mixture.
- Listen to the extracted audio.
- Download the extracted audio.
- Use the desktop or mobile-friendly interface.
- Access the mobile interface from another device on the same Wi-Fi network.

---

## 2. Model and Training

The application uses the USEF-TFGridNet architecture fine-tuned on the SANADA dataset.

Training was performed in three stages:

| Training Stage | Epochs | Validation SI-SNRi |
|---|---:|---:|
| Stage A | 10 | 17.49 dB |
| Stage B | 5 | 14.15 dB |
| Stage C | 3 | 12.56 dB |

The production application uses the Stage C checkpoint by default.

### Production Checkpoint

| Property | Value |
|---|---|
| Checkpoint | `best_stage_c_sanada.pt` |
| Training stage | Stage C |
| Best epoch | 3 |
| Parameters | 15,641,885 |
| Validation SI-SNRi | 12.56 dB |
| SHA-256 | `C184FE04C7C1FEC9C5B1FA00D405365AEEEABFA253EE9B926874E6D000F2A7D6` |

### Checkpoint Selection Priority

The backend selects a checkpoint in the following order:

1. Checkpoint specified by the `USEF_CHECKPOINT` environment variable.
2. `backend/checkpoints/best_stage_c_sanada.pt`
3. `backend/checkpoints/usef_tfgridnet_wsj02mix.pth.tar`

The Stage C checkpoint is not included in the Git repository. It must be obtained separately from the project team or the project's training archive and placed in the expected checkpoint directory.

The pretrained baseline checkpoint is associated with the upstream USEF-TSE project. See the upstream reference links below.

---

## 3. Evaluation Results

The fine-tuned Stage C model was evaluated on 1,500 held-out SANADA test samples.

| Speaker Category | Baseline SI-SNRi | Stage C SI-SNRi |
|---|---:|---:|
| 2 speakers | 2.17 dB | 13.97 dB |
| 4 speakers | 3.55 dB | 14.35 dB |
| 9 speakers | 0.79 dB | 9.99 dB |
| **Overall** | **1.71 dB** | **11.68 dB** |

**Overall improvement: +9.97 dB SI-SNRi**

- Total evaluation samples: 1,500
- Failed samples: 0

Detailed evaluation information is available in `docs/EVALUATION_RESULTS.md` and `outputs/evaluation_results/`.

---

## 4. Requirements

Install the following before running the application:

- Python 3.10 or later
- PyTorch 2.x or compatible version
- Node.js 18 or later
- npm

A compatible PyTorch installation is required for the machine's operating system and available hardware.

---

## 5. Installation

### Step 1: Clone the repository

```bash
git clone https://github.com/sahithiambathi/USEF-TSE-Target-Speaker-Extraction.git
cd USEF-TSE-Target-Speaker-Extraction
```

### Step 2: Install Python dependencies

From the repository root:

```bash
pip install -r backend/requirements.txt
```

### Step 3: Install frontend dependencies

Run the following commands from the repository root:

```bash
cd frontend
npm install
cd ..

cd frontend-user
npm install
cd ..

cd frontend-user-mobile
npm install
cd ..
```

### Step 4: Add the model checkpoints

Create the checkpoint directory if it does not already exist:

```bash
mkdir backend\checkpoints
```

Place the required checkpoint files inside:

```text
backend/checkpoints/
├── best_stage_c_sanada.pt
└── usef_tfgridnet_wsj02mix.pth.tar
```

The Stage C checkpoint must be obtained separately from the project team or training archive. The pretrained baseline checkpoint can be obtained from the upstream USEF-TSE project.

**Note:** Model checkpoints and the training archive are excluded from this Git repository. A fresh clone does not automatically contain them.

---

## 6. Running the Application

Run the commands from the repository root.

### Developer / Research Interface

```bash
python run_app.py
```

Open:

`http://localhost:5173`

### Desktop User Interface

```bash
python run_app_user.py
```

Open:

`http://localhost:5174`

### Mobile User Interface

```bash
python run_app_user_mobile.py
```

Open:

`http://localhost:5175`

### Accessing the Mobile Interface from a Phone

1. Connect the phone and computer to the same Wi-Fi network.
2. Find the computer's local IPv4 address.
3. Start the mobile launcher.
4. Open the following address in the phone's browser, replacing the placeholder with the computer's IP address:

```text
http://<YOUR-LAPTOP-IP>:5175
```

For example, the address will look like:

```text
http://192.168.x.x:5175
```

Normal browser access and audio extraction work over the local network when the computer's firewall and network settings allow the connection.

**PWA installation note:** Full Progressive Web App installation and Service Worker functionality require a secure context, generally HTTPS or localhost. Plain HTTP access through a LAN IP may allow normal browser usage but restrict PWA installation features.

---

## 7. Audio Processing Pipeline

The backend processes uploaded audio through the following stages:

1. **Audio Upload:** Receives the mixed audio and target-speaker reference audio.
2. **Audio Preparation:** Converts audio to mono and resamples it to the model's required sample rate.
3. **Reference Processing:** Applies energy-based Voice Activity Detection (VAD) to the reference audio.
4. **Target Speaker Extraction:** Performs model inference using USEF-TFGridNet at 8 kHz.
5. **Output Resampling:** Resamples the extracted audio from 8 kHz to 16 kHz.
6. **Output Preparation:** Aligns the output length, applies peak protection, and writes a 16-bit PCM WAV file.
7. **Audio Playback and Download:** Returns the extracted audio to the frontend.

### Sample Rate Information

The model performs its actual inference at **8 kHz**.

The final extracted audio is resampled to **16 kHz** for output compatibility.

| Stage | Sample Rate |
|---|---:|
| Model input and inference | 8 kHz |
| Final extracted audio | 16 kHz |
| `/api/status` model sample-rate field | 8 kHz |
| `/api/extract` output sample-rate field | 16 kHz |

Resampling the output to 16 kHz does not restore audio frequencies that were not present in the original 8 kHz signal. It changes the output sampling rate for compatibility.

### Supported Audio Formats

- WAV
- MP3
- FLAC
- OGG
- M4A

---

## 8. Backend API

The application uses a FastAPI backend.

Default backend address:

`http://127.0.0.1:8000`

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Backend health check |
| GET | `/api/health` | API health check |
| GET | `/api/status` | Model and application status |
| GET | `/api/samples` | List available demo samples |
| GET | `/api/samples/{filename}` | Retrieve a sample audio file |
| POST | `/api/extract` | Extract the target speaker |
| GET | `/api/audio/{filename}` | Retrieve extracted audio |

### Extraction Request

The `POST /api/extract` endpoint accepts two audio files:

- `mixed_audio`
- `reference_audio`

The backend processes these inputs and returns the extraction result, including the output audio information.

---

## 9. Project Directory Structure

```text
USEF-TSE-Target-Speaker-Extraction/
│
├── backend/
│   ├── app.py
│   ├── inference.py
│   ├── requirements.txt
│   ├── .env.example
│   ├── checkpoints/
│   ├── samples/
│   └── temp/
│
├── frontend/
│   ├── src/
│   ├── package.json
│   └── vite.config.js
│
├── frontend-user/
│   ├── src/
│   ├── package.json
│   └── vite.config.js
│
├── frontend-user-mobile/
│   ├── public/
│   ├── src/
│   ├── package.json
│   └── vite.config.js
│
├── original-USEF-TSE/
│   └── models/
│
├── docs/
│   ├── STAGE_C_CHECKPOINT.md
│   ├── TRAINING_STAGES.md
│   ├── EVALUATION_RESULTS.md
│   ├── architecture.jpeg
│   └── reports/
│
├── experiments/
│   ├── stage_a/
│   ├── stage_b/
│   └── stage_c/
│
├── outputs/
│   └── evaluation_results/
│       └── full_evaluation_results.csv
│
├── notebooks/
│   └── SANADA_TSE_Training.ipynb
│
├── training_archive/
│
├── run_app.py
├── run_app_user.py
├── run_app_user_mobile.py
├── .gitignore
└── README.md
```

**Note:** Checkpoints, training archives, temporary outputs, and other ignored files may be present in a local working copy but are not necessarily included in a fresh GitHub clone.

---

## 10. Project Documentation

| Document | Description |
|---|---|
| `docs/STAGE_C_CHECKPOINT.md` | Production checkpoint details |
| `docs/TRAINING_STAGES.md` | Stage A, B, and C training information |
| `docs/EVALUATION_RESULTS.md` | Evaluation methodology and results |
| `docs/architecture.jpeg` | Project architecture diagram |
| `docs/reports/` | Detailed technical, inference, metric verification, and training diagnostic reports |
| `notebooks/SANADA_TSE_Training.ipynb` | SANADA training notebook |

---

## 11. Technologies Used

### Backend
- Python
- FastAPI
- PyTorch
- Torchaudio
- Uvicorn

### Frontend
- React
- Vite
- JavaScript
- HTML
- CSS

### Model
- USEF-TFGridNet
- Target Speaker Extraction
- SI-SNRi-based evaluation

---

## 12. References

1. Bang et al., **USEF-TSE: Universal Speaker Embedding Free Target Speaker Extraction**, arXiv:2409.02615.  
   https://arxiv.org/abs/2409.02615

2. Original USEF-TSE GitHub repository:  
   https://github.com/ZBang/USEF-TSE

3. Project repository:  
   https://github.com/sahithiambathi/USEF-TSE-Target-Speaker-Extraction

---

## 13. Acknowledgement

This project extends the original USEF-TSE research with SANADA dataset fine-tuning and a web application supporting developer, desktop, and mobile interfaces.

The application demonstrates target speaker extraction using a reference recording and a mixed audio recording.
