import os
import sys
import threading
import time
from collections import OrderedDict
from pathlib import Path
import numpy as np
import soundfile as sf
import torch
import torch.nn as nn
from scipy import signal

# Add original-USEF-TSE to sys.path to access model architectures without modifying original code
ROOT_DIR = Path(__file__).resolve().parent.parent
ORIGINAL_REPO_DIR = ROOT_DIR / "original-USEF-TSE"
if str(ORIGINAL_REPO_DIR) not in sys.path:
    sys.path.insert(0, str(ORIGINAL_REPO_DIR))

try:
    from models.model_USEF_TFGridNet import Tar_Model
    from models.local.TFgridnet import TF_gridnet_attentionblock
    USEF_IMPORTS_AVAILABLE = True
except ImportError as e:
    USEF_IMPORTS_AVAILABLE = False
    IMPORT_ERROR = str(e)


class CleanSTFT(nn.Module):
    """Clean STFT module compliant with PyTorch 2.x standard STFT."""
    def __init__(self, n_fft=128, hop_length=64, win_length=128):
        super().__init__()
        self.n_fft = n_fft
        self.hop_length = hop_length
        self.win_length = win_length

    def forward(self, y):
        # y: [B, C, T] or [B, T]
        num_dims = y.dim()
        batch_size = y.shape[0]
        num_samples = y.shape[-1]
        if num_dims == 3:
            y = y.reshape(-1, num_samples)

        window = torch.hann_window(self.win_length, device=y.device)
        complex_stft = torch.stft(
            y,
            self.n_fft,
            self.hop_length,
            self.win_length,
            window=window,
            return_complex=True,
        )
        _, num_freqs, num_frames = complex_stft.shape
        if num_dims == 3:
            complex_stft = complex_stft.reshape(batch_size, -1, num_freqs, num_frames)

        mag = torch.abs(complex_stft)
        phase = torch.angle(complex_stft)
        real = complex_stft.real
        imag = complex_stft.imag
        return mag, phase, real, imag, complex_stft


class CleaniSTFT(nn.Module):
    """Clean inverse STFT module compliant with PyTorch 2.x."""
    def __init__(self, n_fft=128, hop_length=64, win_length=128, length=None):
        super().__init__()
        self.n_fft = n_fft
        self.hop_length = hop_length
        self.win_length = win_length
        self.length = length

    def forward(self, features, input_type="real_imag"):
        if input_type == "real_imag":
            real, imag = features
            c = torch.complex(real, imag)
        elif input_type == "complex":
            c = features
        elif input_type == "mag_phase":
            mag, phase = features
            c = torch.complex(mag * torch.cos(phase), mag * torch.sin(phase))
        else:
            raise NotImplementedError(f"Unsupported input_type: {input_type}")

        window = torch.hann_window(self.win_length, device=c.device)
        return torch.istft(
            c,
            self.n_fft,
            self.hop_length,
            self.win_length,
            window=window,
            length=self.length,
        )


class USEFExtractor:
    """
    Universal Speaker Embedding Free Target Speaker Extraction Engine.

    =============================================================================
    AUDIO SAMPLE RATE PIPELINE EXPLANATION:
    - Training Checkpoint: The pretrained USEF-TFGridNet weights (wsj02mix) were
      trained strictly on 8,000 Hz (8 kHz) audio with 128-point STFT analysis.
    - Preprocessing:
        1. Original audio (which may be 16kHz, 44.1kHz, 48kHz, etc.) is detected
           via soundfile.read().
        2. If original sample rate != 8000 Hz, scipy.signal.resample converts the
           signal to TARGET_SR (8000 Hz) before computing the STFT.
    - Inference:
        Neural network forward pass operates in the 8 kHz time-frequency domain.
        The extracted waveform produced by inverse STFT has an inherent bandwidth
        limited by the 8 kHz Nyquist frequency (4,000 Hz).
    - Output:
        The extracted speech waveform is written to disk as a 16-bit PCM WAV at
        8,000 Hz. Upsampling back to 48 kHz would only interpolate empty high
        frequencies (above 4 kHz) without adding authentic harmonic content,
        unnecessarily inflating file sizes and introducing interpolation artifacts.
    =============================================================================
    """

    TARGET_SR = 8000  # Model trained on 8kHz WSJ0-2mix speech

    def __init__(self, checkpoint_path: str = None, async_init: bool = False):
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.checkpoint_path = checkpoint_path or str(
            ROOT_DIR / "backend" / "checkpoints" / "usef_tfgridnet_wsj02mix.pth.tar"
        )
        self.model = None
        self.model_status = "uninitialized"
        self.status_detail = "Waiting to initialize..."
        self._init_lock = threading.Lock()
        self._init_start_time = None
        self.init_duration = None

        if async_init:
            self._thread = threading.Thread(target=self._initialize_model, daemon=True)
            self._thread.start()
        else:
            self._initialize_model()

    def start_background_init(self):
        """Spawns background initialization thread if not already started or ready."""
        with self._init_lock:
            if self.model_status in ("loading", "ready"):
                return
            self._thread = threading.Thread(target=self._initialize_model, daemon=True)
            self._thread.start()

    def _initialize_model(self):
        with self._init_lock:
            if self.model_status == "ready":
                return

            self._init_start_time = time.perf_counter()
            self.model_status = "loading"
            self.status_detail = "Loading TFGridNet layers and PyTorch checkpoint..."
            print(f"[MODEL] Loading checkpoint from: {self.checkpoint_path}")
            print(f"[MODEL] Device: {str(self.device).upper()}")

            if not USEF_IMPORTS_AVAILABLE:
                self.model_status = "error"
                self.status_detail = f"Failed to import USEF-TSE architecture: {IMPORT_ERROR}"
                print(f"[MODEL] [ERROR] {self.status_detail}")
                return

            if not os.path.exists(self.checkpoint_path):
                self.model_status = "checkpoint_missing"
                self.status_detail = (
                    f"Checkpoint file not found at {self.checkpoint_path}. "
                    "Download the pretrained weights from Hugging Face (ZBang/USEF-TSE)."
                )
                print(f"[MODEL] [ERROR] {self.status_detail}")
                return

            try:
                t_arch_start = time.perf_counter()
                stft = CleanSTFT(n_fft=128, hop_length=64, win_length=128)
                istft = CleaniSTFT(n_fft=128, hop_length=64, win_length=128)
                att = TF_gridnet_attentionblock(
                    emb_dim=128,
                    n_freqs=65,
                    n_head=4,
                    approx_qk_dim=512,
                    activation="prelu",
                )
                self.model = Tar_Model(
                    stft=stft,
                    istft=istft,
                    real_att=att,
                    n_freqs=65,
                    hidden_channels=256,
                    n_head=4,
                    emb_dim=128,
                    emb_ks=1,
                    emb_hs=1,
                    num_layers=6,
                )

                # Load checkpoint
                t_ckpt_start = time.perf_counter()
                ckpt = torch.load(self.checkpoint_path, map_location="cpu", weights_only=False)
                t_ckpt_end = time.perf_counter()
                ckpt_duration = round(t_ckpt_end - t_ckpt_start, 2)
                print(f"[MODEL] Checkpoint loaded in {ckpt_duration:.2f} seconds")

                sd = OrderedDict()
                for k, v in ckpt["model_state_dict"].items():
                    name = k.replace("module.", "").replace("convolution_", "convolution_module.")
                    sd[name] = v

                missing, unexpected = self.model.load_state_dict(sd, strict=False)
                self.model.to(self.device)
                self.model.eval()

                total_params = sum(p.numel() for p in self.model.parameters())
                self.init_duration = round(time.perf_counter() - self._init_start_time, 2)
                self.model_status = "ready"
                self.status_detail = (
                    f"USEF-TFGridNet loaded successfully on {self.device} "
                    f"({total_params:,} parameters)."
                )
                print(f"[MODEL] Initialization completed in {self.init_duration:.2f} seconds")
                print(f"[MODEL] Ready ({total_params:,} parameters on {str(self.device).upper()})")
            except Exception as e:
                self.model_status = "error"
                self.status_detail = f"Error loading checkpoint: {str(e)}"
                print(f"[MODEL] [ERROR] {self.status_detail}")

    def load_and_preprocess_audio(self, file_path: str) -> dict:
        """
        Loads audio file, measures durations, records original sample rate,
        converts to mono, and resamples to TARGET_SR (8000 Hz).
        """
        t0 = time.perf_counter()
        data, original_sr = sf.read(file_path, dtype="float32")
        t_read = time.perf_counter() - t0

        # Mono conversion
        if data.ndim > 1:
            data = np.mean(data, axis=1)

        duration = len(data) / original_sr

        # Resample to 8kHz if needed
        t_resample_start = time.perf_counter()
        if original_sr != self.TARGET_SR:
            num_target_samples = int(round(len(data) * self.TARGET_SR / original_sr))
            data = signal.resample(data, num_target_samples)
        t_resample = time.perf_counter() - t_resample_start

        # Avoid zero variance
        if np.std(data) < 1e-7:
            data = data + 1e-6 * np.random.randn(*data.shape).astype(np.float32)

        return {
            "data": data.astype(np.float32),
            "duration": duration,
            "original_sr": original_sr,
            "preprocessed_sr": self.TARGET_SR,
            "load_duration": round(t_read, 3),
            "resample_duration": round(t_resample, 3),
        }

    def extract(self, mix_path: str, aux_path: str, output_path: str) -> dict:
        """
        Runs USEF-TSE target speaker extraction given mixture and reference audio.
        Reuses the preloaded in-memory model (does NOT reload weights).
        """
        if self.model_status != "ready" or self.model is None:
            raise RuntimeError(f"USEF-TSE model is not ready: {self.status_detail}")

        print("\n" + "=" * 50)
        print("[EXTRACTION] Request received")
        total_start_time = time.perf_counter()

        # 1. Preprocess mixture audio
        t_mix_start = time.perf_counter()
        mix_info = self.load_and_preprocess_audio(mix_path)
        t_mix_duration = time.perf_counter() - t_mix_start

        # 2. Preprocess reference audio
        t_ref_start = time.perf_counter()
        ref_info = self.load_and_preprocess_audio(aux_path)
        t_ref_duration = time.perf_counter() - t_ref_start

        total_preprocess_time = round(t_mix_duration + t_ref_duration, 3)

        print(f"[AUDIO] Mixture original sample rate: {mix_info['original_sr']} Hz")
        print(f"[AUDIO] Reference original sample rate: {ref_info['original_sr']} Hz")
        print(f"[AUDIO] Mixture preprocessed sample rate: {mix_info['preprocessed_sr']} Hz")
        print(f"[AUDIO] Reference preprocessed sample rate: {ref_info['preprocessed_sr']} Hz")
        print(f"[AUDIO] Model inference sample rate: {self.TARGET_SR} Hz")
        print(f"[PREPROCESS] Duration: {total_preprocess_time:.2f} seconds")

        mix_audio = mix_info["data"]
        aux_audio = ref_info["data"]

        # Convert to torch tensor [1, T]
        mix_tensor = torch.from_numpy(mix_audio).unsqueeze(0).to(self.device)
        aux_tensor = torch.from_numpy(aux_audio).unsqueeze(0).to(self.device)

        # 3. Model Inference (reusing loaded model)
        t_inf_start = time.perf_counter()
        with torch.no_grad():
            est_source = self.model(mix_tensor, aux_tensor)
            est_np = est_source.squeeze().cpu().numpy()
        inference_time = round(time.perf_counter() - t_inf_start, 2)
        print(f"[INFERENCE] Duration: {inference_time:.2f} seconds")

        # Handle size matching and normalization
        min_len = min(len(est_np), len(mix_audio))
        est_np = est_np[:min_len]

        # Prevent clipping while preserving dynamics
        peak = np.max(np.abs(est_np))
        if peak > 0.99:
            est_np = est_np / (peak + 1e-5) * 0.95

        # 4. Save output WAV file at TARGET_SR (8000 Hz)
        t_save_start = time.perf_counter()
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        sf.write(output_path, est_np, self.TARGET_SR, subtype="PCM_16")
        save_time = round(time.perf_counter() - t_save_start, 3)

        print(f"[AUDIO] Extracted output sample rate: {self.TARGET_SR} Hz")
        print(f"[AUDIO] Output file sample rate: {self.TARGET_SR} Hz")
        print(f"[SAVE] Duration: {save_time:.2f} seconds")

        total_elapsed_time = round(time.perf_counter() - total_start_time, 2)
        extracted_duration = round(len(est_np) / self.TARGET_SR, 2)
        print(f"[EXTRACTION] Total duration: {total_elapsed_time:.2f} seconds")
        print("=" * 50 + "\n")

        return {
            "output_path": output_path,
            "output_filename": os.path.basename(output_path),
            "mix_duration": round(mix_info["duration"], 2),
            "aux_duration": round(ref_info["duration"], 2),
            "extracted_duration": extracted_duration,
            "processing_time": total_elapsed_time,
            "inference_time": inference_time,
            "preprocess_time": total_preprocess_time,
            "save_time": save_time,
            "sample_rate": self.TARGET_SR,
            "model_name": "USEF-TFGridNet (WSJ0-2mix)",
            "device": str(self.device),
        }
