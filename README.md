# USEF-TSE: Target Speaker Extraction Web Application

A full-stack web application for demonstrating **Universal Speaker Embedding Free Target Speaker Extraction (USEF-TSE)** using a pretrained USEF-TFGridNet model.

This project integrates the original USEF-TSE research implementation with three web application interfaces: a main research/demo interface, a desktop user interface, and a mobile-friendly Progressive Web App (PWA).

Users can upload a multi-speaker audio mixture and a short reference recording of the target speaker, extract the target speaker's speech, listen to the result, and download the extracted audio.

**Based on the research paper:**  
USEF-TSE: Universal Speaker Embedding Free Target Speaker Extraction by Z. Bang et al.  
[Research Paper – arXiv:2409.02615](https://arxiv.org/abs/2409.02615)

---

## 🚀 Key Features

- **Deep Learning-Based Extraction:** Uses a pretrained USEF-TFGridNet model.
- **Two Audio Inputs:** Upload a mixed audio recording and a reference recording of the target speaker.
- **Target Speaker Extraction:** Processes the audio through the USEF-TSE inference pipeline.
- **Interactive Audio Playback:** Listen to input recordings using integrated audio players and waveform visualizations.
- **Extraction Results:** Listen to and download the extracted target speech as a WAV file.
- **Demo Samples:** Load built-in sample recordings to try the application.
- **Three Application Interfaces:** Main research/demo, desktop user, and mobile user interfaces.
- **Progressive Web App (PWA):** Mobile interface supports installation on compatible devices.
- **Backend Model Status:** Check model initialization and readiness through the application.
- **Full-Stack Architecture:** React frontend integrated with a FastAPI and PyTorch backend.

## 🖥️ Application Interfaces

The project provides three ways to interact with the USEF-TSE system.

### 1. Main Research/Demo Application

- Designed for demonstrating the target speaker extraction system.
- Provides audio upload, playback, extraction, and output download.
- Includes model status information and demo sample functionality.

**Run:**
```bash
python run_app.py
```

**URL:** http://localhost:5173

### 2. Desktop User Application

- Provides a dedicated, user-friendly interface.
- Supports mixture and reference audio uploads.
- Includes audio playback, extraction controls, and output download.

**Run:**
```bash
python run_app_user.py
```

**URL:** http://localhost:5174

### 3. Mobile User Application (PWA)

- Provides a mobile-friendly interface.
- Supports audio uploads and target speaker extraction.
- Includes mobile-optimized audio playback and output controls.
- Supports installation as a Progressive Web App on compatible devices.

**Run:**
```bash
python run_app_user_mobile.py
```

**Local URL:** http://localhost:5175

**Access from a mobile phone:**

1. Connect your phone and computer to the same Wi-Fi network.
2. Start the mobile application using `python run_app_user_mobile.py`.
3. Open the phone-access URL printed in the terminal.
4. Open the URL in Chrome on your Android phone.
5. Select **Install App** or use Chrome's **Add to Home screen** option.

The launcher displays the computer's LAN IP address and mobile access URL.

---

## 🧠 How USEF-TFGridNet Works

The application uses USEF-TFGridNet as its target speaker extraction model.

At a high level, the model follows these stages:

1. **Audio Encoding:** The mixture and reference audio are transformed into time-frequency representations using STFT-based processing and encoded into feature representations.
2. **Feature Fusion:** Mixture and reference features are combined using reference-conditioned cross-attention.
3. **TF-GridNet Separator:** The fused features are processed by the TF-GridNet separator to estimate the target speaker's speech representation.
4. **Audio Reconstruction:** The estimated representation is reconstructed into a time-domain audio signal using inverse STFT (iSTFT).

### TF-GridNet Separator Components

| Component | Function |
|---|---|
| Intra-frame full-band module | Uses a bidirectional LSTM to model frequency-related information within each frame. |
| Inter-frame sub-band temporal module | Uses a bidirectional LSTM to model temporal relationships across frames. |
| Cross-frame self-attention | Captures relationships between different time frames using attention. |

**Note:** Reference-conditioned cross-attention in the feature fusion stage and cross-frame self-attention inside the separator are two distinct attention operations.

---

## 🖼️ System Architecture

The following diagram illustrates the overall architecture and workflow of the application. 
![USEF-TSE System Architecture](docs/architecture.jpeg)

### Application Workflow

1. The user uploads a mixed audio recording and a target speaker reference recording.
2. The selected React frontend sends both audio inputs to the FastAPI backend.
3. The backend validates and preprocesses the uploaded audio.
4. The USEF-TFGridNet model processes the mixture and reference features.
5. The model estimates the target speaker's speech.
6. The backend returns the extracted audio to the frontend.
7. The user can listen to and download the extracted WAV file.

All three interfaces communicate with the same backend running on port `8000`.

---

## 🛠️ Technology Stack

| Component | Technology |
|---|---|
| Frontend | React, Vite |
| Styling | Tailwind CSS |
| Backend | Python, FastAPI |
| Deep Learning | PyTorch |
| Extraction Model | USEF-TFGridNet |
| Audio Processing | STFT / iSTFT |
| Audio Resampling | SciPy |
| Audio File Handling | SoundFile |
| Communication | REST API |
| Mobile Application | Progressive Web App (PWA) |

---

## 📁 Repository Structure

```text
USEF-TSE-Target-Speaker-Extraction/
│
├── original-USEF-TSE/             # Original research source code
│   ├── config/                    # Model configurations
│   ├── models/                    # Model architectures and layers
│   ├── dataset/                   # Dataset loading utilities
│   ├── trainer/                   # Training routines
│   ├── utils/                     # Supporting utilities
│   └── LICENSE                    # Original research license
│
├── backend/
│   ├── app.py                     # FastAPI application and API endpoints
│   ├── inference.py               # USEF-TFGridNet inference pipeline
│   ├── create_samples.py          # Demo sample generation
│   ├── requirements.txt           # Python dependencies
│   ├── checkpoints/               # Pretrained model checkpoint location
│   ├── samples/                   # Built-in demo audio samples
│   └── temp/                      # Temporary audio files
│
├── frontend/                      # Main research/demo interface
│   ├── public/                    # Static assets and PWA files
│   ├── src/
│   │   ├── components/            # React components
│   │   ├── hooks/                 # Custom React hooks
│   │   ├── App.jsx
│   │   └── index.css
│   └── package.json
│
├── frontend-user/                 # Desktop user interface
│   ├── public/                    # Static assets and PWA files
│   ├── src/
│   │   ├── components/
│   │   ├── context/
│   │   ├── hooks/
│   │   ├── App.jsx
│   │   └── index.css
│   └── package.json
│
├── frontend-user-mobile/          # Mobile user interface
│   ├── public/                    # Icons, manifest and service worker
│   ├── src/
│   │   ├── components/
│   │   ├── context/
│   │   ├── hooks/
│   │   ├── App.jsx
│   │   └── index.css
│   └── package.json
│
├── docs/
│   └── architecture.jpeg          # System architecture diagram
│
├── run_app.py                     # Main application launcher
├── run_app_user.py                # Desktop user application launcher
├── run_app_user_mobile.py         # Mobile application launcher
│
└── README.md
```

---

## 💻 Installation and Setup

### 1. Prerequisites

Install the following:

- Python 3.10 or later
- Node.js compatible with Vite 8 (Node.js 20.19+ or 22.12+)
- npm
- Git

### 2. Clone the Repository

```bash
git clone https://github.com/sahithiambathi/USEF-TSE-Target-Speaker-Extraction.git

cd USEF-TSE-Target-Speaker-Extraction
```

### 3. Create and Activate a Python Virtual Environment

**Windows:**

```powershell
python -m venv .venv
.venv\Scripts\activate
```

**Linux/macOS:**

```bash
python -m venv .venv
source .venv/bin/activate
```

### 4. Install Backend Dependencies

From the project root:

```bash
pip install -r backend/requirements.txt
```

### 5. Install Frontend Dependencies

Install dependencies separately for all three frontend applications.

**Main frontend:**

```bash
cd frontend
npm install
cd ..
```

**Desktop user frontend:**

```bash
cd frontend-user
npm install
cd ..
```

**Mobile user frontend:**

```bash
cd frontend-user-mobile
npm install
cd ..
```

These installation steps are required during the initial setup or whenever dependencies change.

---

## 📦 Pretrained Model Checkpoint Setup

The pretrained model checkpoint is not included in this GitHub repository because of its large file size.

The application requires the USEF-TFGridNet checkpoint to perform target speaker extraction.

**Expected checkpoint location:**

```text
backend/
└── checkpoints/
    └── usef_tfgridnet_wsj02mix.pth.tar
```

Before running the application:

1. Obtain the pretrained checkpoint from an authorized source.
2. Refer to `backend/checkpoints/README.md` for checkpoint setup instructions.
3. Place the downloaded checkpoint inside `backend/checkpoints/`.
4. Ensure the filename is exactly:

```text
usef_tfgridnet_wsj02mix.pth.tar
```

**Note:** The application cannot perform model inference without the required checkpoint.

---

## ▶️ Running the Applications

Run the desired launcher from the project root after installing dependencies and placing the checkpoint.

| Application | Command | Frontend URL |
|---|---|---|
| Main research/demo | `python run_app.py` | http://localhost:5173 |
| Desktop user | `python run_app_user.py` | http://localhost:5174 |
| Mobile user | `python run_app_user_mobile.py` | http://localhost:5175 |

The launchers automatically check the backend and start it when necessary. The applications share the FastAPI backend.

**Backend API:** http://127.0.0.1:8000  
**API Documentation:** http://127.0.0.1:8000/docs

To stop a running application, press `Ctrl+C` in its terminal.

---

## 🧪 Demonstration Workflow

1. Start one of the three applications.
2. Open its URL in a browser.
3. Check the backend/model status indicator.
4. Click **Load Demo Samples** if available, or upload your own audio recordings.
5. Upload a multi-speaker mixture.
6. Upload a reference recording of the target speaker.
7. Listen to both input recordings.
8. Click **Extract Target Speaker**.
9. Wait for the extraction process to finish.
10. Listen to the extracted target speech.
11. Click **Download WAV** to save the output.

Extraction time depends on the input audio duration and available hardware. The quality of the extracted speech may vary depending on the audio and reference recording.

---

## 🔌 API Endpoints

The backend exposes REST API endpoints through FastAPI.

| Endpoint | Purpose |
|---|---|
| `/health` | Basic backend health check |
| `/api/health` | Backend and model readiness check |
| `/api/status` | Model status and runtime information |
| `/api/extract` | Submit audio for target speaker extraction |
| `/api/samples/{filename}` | Retrieve a built-in demo sample |

Interactive API documentation is available at:

http://127.0.0.1:8000/docs

---

## ⚠️ Limitations and Notes

- The pretrained checkpoint must be obtained separately.
- Extraction performance depends on the available CPU/GPU hardware.
- The inference pipeline uses an 8 kHz model sample rate.
- Output quality depends on the mixture audio, reference recording, and speaker overlap.
- Mobile phone access requires the phone and computer to be connected to the same Wi-Fi network.
- The mobile application must be accessed through the LAN URL printed by its launcher for phone testing.
- PWA installation availability depends on browser and platform support.
- The application is intended as an academic research demonstration and not as a production-grade speech processing service.

---

## 📚 Original Research and Attribution

This project is based on the research work:

**USEF-TSE: Universal Speaker Embedding Free Target Speaker Extraction**

- Research paper: https://arxiv.org/abs/2409.02615
- Original repository: https://github.com/ZBang/USEF-TSE
- Original code license: Creative Commons Attribution-NonCommercial 4.0 International (CC BY-NC 4.0)
- License details: https://creativecommons.org/licenses/by-nc/4.0/

The original USEF-TSE source code is retained in `original-USEF-TSE/` with its original LICENSE file.

This project adds three web application interfaces, backend integration, audio inference functionality, and PWA support. These additional application components are separate contributions.

The original research code is attributed to its respective authors. This project is an independent academic implementation and is not an official release of the original authors.