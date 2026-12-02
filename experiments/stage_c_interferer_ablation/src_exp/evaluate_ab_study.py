"""
Held-Out Evaluation Script for Stage C vs Arm A (Original) vs Arm B (Corrected Interference).

Evaluates any list of checkpoints identically on held-out 2-, 4-, and 9-speaker SANADA test sets
using unmodified USEFInferenceEngine (16k -> 8k hann-sinc, -30 dB VAD enrollment, 8k -> 16k recon).
Reports per-category SI-SNRi, SI-SDR, true interference leakage, and target preservation, plus the
difficult 9-speaker benchmark (Org_Mix_9_Sounds/test/mix_00000.wav, target Speaker4).
"""
import argparse
import hashlib
import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
import pandas as pd
import torch

EXP_SRC_DIR = Path(__file__).resolve().parent
if str(EXP_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(EXP_SRC_DIR))

from inference import USEFInferenceEngine, compute_sisnr, load_audio_wav
from losses import interferer_leakage_loss, sisdr

ATTEN_3DB = 10.0 ** (-3.0 / 20.0)
DEFAULT_MIX_TYPES = ["Org_Mix_2_Sounds", "Org_Mix_4_Sounds", "Org_Mix_9_Sounds"]


def compute_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def resolve_sanada_path(datasets_dir: Path, rel_path: str) -> Path:
    p1 = datasets_dir / rel_path
    if p1.exists():
        return p1
    stripped = rel_path.replace("SANADA/", "", 1)
    p2 = datasets_dir / stripped
    if p2.exists():
        return p2
    raise FileNotFoundError(f"Cannot resolve SANADA path {rel_path} under {datasets_dir}")


def find_heldout_reference(datasets_dir: Path, speaker_label: str, exclude_file: Path) -> Path:
    """Strictly resolves held-out enrollment utterance from test split first."""
    base = datasets_dir / "SANADA" if (datasets_dir / "SANADA").exists() else datasets_dir
    candidate_dirs = [
        base / "Multichannel4SpeakersTrim" / "test" / speaker_label,
        base / "Multichannel9SpeakersTrim" / "test" / speaker_label,
        base / "Multichannel4SpeakersTrim" / "val" / speaker_label,
        base / "Multichannel9SpeakersTrim" / "val" / speaker_label,
    ]
    for c_dir in candidate_dirs:
        if c_dir.exists():
            for w in sorted(c_dir.glob("*.wav")):
                if w.resolve() != exclude_file.resolve():
                    return w
    raise FileNotFoundError(f"No held-out reference file found for {speaker_label} under {base}")


def compute_projection_metrics(
    est: torch.Tensor,
    mix: torch.Tensor,
    target: torch.Tensor,
    true_interf: torch.Tensor,
    target_gain: float,
    eps: float = 1e-12,
) -> Dict[str, float]:
    """Computes SI-SNR, SI-SDR, true interferer leakage, and target preservation at 16 kHz."""
    y = est.squeeze().double().cpu().numpy()
    m = mix.squeeze().double().cpu().numpy()
    s_t = target.squeeze().double().cpu().numpy()
    s_i = true_interf.squeeze().double().cpu().numpy()
    L = min(len(y), len(m), len(s_t), len(s_i))
    y, m, s_t, s_i = y[:L], m[:L], s_t[:L], s_i[:L]

    in_sisnr = compute_sisnr(torch.from_numpy(m).float(), torch.from_numpy(s_t).float())
    out_sisnr = compute_sisnr(torch.from_numpy(y).float(), torch.from_numpy(s_t).float())

    in_sisdr = float(sisdr(torch.from_numpy(m).unsqueeze(0).float(), torch.from_numpy(s_t).unsqueeze(0).float(), zero_mean=False).item())
    out_sisdr = float(sisdr(torch.from_numpy(y).unsqueeze(0).float(), torch.from_numpy(s_t).unsqueeze(0).float(), zero_mean=False).item())

    leak_cos2 = float(
        interferer_leakage_loss(
            torch.from_numpy(y).unsqueeze(0).float(),
            torch.from_numpy(s_i).unsqueeze(0).float(),
        ).item()
    )

    # 2-basis OLS projection: y = beta_t * s_t + beta_i * s_i + r
    basis = np.column_stack([s_t, s_i])
    b_out, _, _, _ = np.linalg.lstsq(basis, y, rcond=None)
    b_mix, _, _, _ = np.linalg.lstsq(basis, m, rcond=None)

    p_y = float(np.sum(y ** 2)) + eps
    p_tar_proj = float(np.sum((b_out[0] * s_t) ** 2))
    p_int_proj = float(np.sum((b_out[1] * s_i) ** 2))

    # Signed and unsigned target correlation
    y_zm = y - np.mean(y)
    st_zm = s_t - np.mean(s_t)
    corr_denom = float(np.linalg.norm(y_zm) * np.linalg.norm(st_zm)) + eps
    target_abs_corr = abs(float(np.dot(y_zm, st_zm)) / corr_denom)

    # Interference suppression ratio (input interferer proj vs output interferer proj)
    suppression_db = 10.0 * np.log10((b_mix[1] ** 2 + eps) / (b_out[1] ** 2 + eps))

    return {
        "input_sisnr_db": in_sisnr,
        "output_sisnr_db": out_sisnr,
        "sisnri_db": out_sisnr - in_sisnr,
        "input_sisdr_db": in_sisdr,
        "output_sisdr_db": out_sisdr,
        "sisdri_db": out_sisdr - in_sisdr,
        "interf_leakage_cos2": leak_cos2,
        "interf_energy_share_pct": (p_int_proj / p_y) * 100.0,
        "interf_suppression_db": float(suppression_db),
        "target_energy_share_pct": (p_tar_proj / p_y) * 100.0,
        "target_abs_corr": target_abs_corr,
        "target_rel_gain": abs(float(b_out[0])) / max(target_gain, 1e-6),
    }


def parse_ckpt_arg(spec: str):
    if "=" not in spec:
        raise ValueError(f"Expected --ckpt NAME=PATH, got: {spec}")
    name, path_str = spec.split("=", 1)
    return name.strip(), Path(path_str).resolve()


def main():
    parser = argparse.ArgumentParser(description="Evaluate Stage C vs Arm A vs Arm B on 2/4/9-speaker test sets")
    parser.add_argument("--ckpt", action="append", required=True, help="Model spec NAME=PATH (repeatable)")
    parser.add_argument("--datasets-dir", type=str, required=True)
    parser.add_argument("--out-dir", type=str, required=True)
    parser.add_argument("--mix-types", nargs="+", default=DEFAULT_MIX_TYPES)
    parser.add_argument("--max-mixtures", type=int, default=0, help="0 = full 100 mixtures per test category")
    parser.add_argument("--device", type=str, default=None)
    parser.add_argument("--use-vad", action="store_true", help="Apply -30 dB energy VAD (standard evaluation setting)")
    args = parser.parse_args()

    datasets_dir = Path(args.datasets_dir).resolve()
    sanada_base = datasets_dir / "SANADA" if (datasets_dir / "SANADA").exists() else datasets_dir
    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    device = args.device or ("cuda" if torch.cuda.is_available() else "cpu")

    models = [parse_ckpt_arg(c) for c in args.ckpt]
    for name, p in models:
        if not p.exists():
            raise FileNotFoundError(f"Checkpoint '{name}' not found: {p}")

    manifest = {name: {"path": str(p), "sha256": compute_sha256(p)} for name, p in models}
    all_records: List[Dict[str, Any]] = []

    for model_name, ckpt_path in models:
        print("\n" + "=" * 80)
        print(f"EVALUATING MODEL: {model_name} | SHA-256: {manifest[model_name]['sha256'][:16]}...")
        print("=" * 80, flush=True)
        engine = USEFInferenceEngine(checkpoint_path=str(ckpt_path), device=device)

        for mt in args.mix_types:
            meta_csv = sanada_base / "Org_Fsd_Mix" / mt / "test" / "metadata.csv"
            df = pd.read_csv(meta_csv)
            n_mix = len(df) if args.max_mixtures <= 0 else min(args.max_mixtures, len(df))
            print(f"\n--- {mt}/test ({n_mix} mixtures) ---", flush=True)

            t_cat = time.perf_counter()
            for i in range(n_mix):
                row = df.iloc[i]
                mix_path = resolve_sanada_path(datasets_dir, row["mixture_path"])
                spk_labels = json.loads(row["speaker_labels"])
                src_files = json.loads(row["source_files"])
                N = len(spk_labels)
                gains = [1.0] + [ATTEN_3DB] * (N - 1)

                mix_16k, sr_m = load_audio_wav(str(mix_path))
                sources_16k = [load_audio_wav(str(resolve_sanada_path(datasets_dir, sf)))[0] for sf in src_files]

                for s_idx, target_spk in enumerate(spk_labels):
                    clean_target_path = resolve_sanada_path(datasets_dir, src_files[s_idx])
                    ref_path = find_heldout_reference(datasets_dir, target_spk, clean_target_path)
                    ref_16k, _ = load_audio_wav(str(ref_path))

                    true_interf_16k = torch.zeros_like(sources_16k[s_idx])
                    for j in range(N):
                        if j != s_idx:
                            true_interf_16k = true_interf_16k + gains[j] * sources_16k[j]

                    est_16k = engine.extract_from_tensors(mix_16k, ref_16k, use_vad=args.use_vad)
                    m = compute_projection_metrics(
                        est=est_16k,
                        mix=mix_16k,
                        target=sources_16k[s_idx],
                        true_interf=true_interf_16k,
                        target_gain=gains[s_idx],
                    )
                    rec = {
                        "model": model_name,
                        "mix_type": mt,
                        "num_speakers": N,
                        "mixture_index": i,
                        "mixture_file": mix_path.name,
                        "speaker_slot": s_idx,
                        "target_speaker": target_spk,
                        "target_file": clean_target_path.name,
                        "reference_file": ref_path.name,
                        **{k: round(v, 5) for k, v in m.items()},
                    }
                    all_records.append(rec)

                if (i + 1) % 25 == 0 or (i + 1) == n_mix:
                    elapsed = time.perf_counter() - t_cat
                    print(f"  Processed {i+1:3d}/{n_mix:3d} mixtures ({elapsed:.1f}s)", flush=True)

    df_all = pd.DataFrame(all_records)
    df_all.to_csv(out_dir / "eval_per_sample.csv", index=False)

    # Aggregate summaries per model and category
    summary_rows = []
    for model_name, _ in models:
        sub_m = df_all[df_all["model"] == model_name]
        for mt in list(args.mix_types) + ["ALL"]:
            sub = sub_m if mt == "ALL" else sub_m[sub_m["mix_type"] == mt]
            if len(sub) == 0:
                continue
            summary_rows.append(
                {
                    "model": model_name,
                    "category": mt,
                    "count": int(len(sub)),
                    "mean_sisnri_db": round(float(sub["sisnri_db"].mean()), 3),
                    "mean_output_sisnr_db": round(float(sub["output_sisnr_db"].mean()), 3),
                    "mean_output_sisdr_db": round(float(sub["output_sisdr_db"].mean()), 3),
                    "mean_sisdri_db": round(float(sub["sisdri_db"].mean()), 3),
                    "mean_interf_leakage_cos2": round(float(sub["interf_leakage_cos2"].mean()), 6),
                    "mean_interf_energy_share_pct": round(float(sub["interf_energy_share_pct"].mean()), 3),
                    "mean_interf_suppression_db": round(float(sub["interf_suppression_db"].mean()), 3),
                    "mean_target_energy_share_pct": round(float(sub["target_energy_share_pct"].mean()), 3),
                    "mean_target_abs_corr": round(float(sub["target_abs_corr"].mean()), 4),
                }
            )

    # Special slice: Org_Mix_9_Sounds/test/mix_00000.wav Speaker4
    mix0_spk4 = df_all[
        (df_all["mix_type"] == "Org_Mix_9_Sounds")
        & (df_all["mixture_file"] == "mix_00000.wav")
        & (df_all["target_speaker"] == "Speaker4")
    ].to_dict(orient="records")

    report = {
        "checkpoints": manifest,
        "use_vad": args.use_vad,
        "max_mixtures_per_category": args.max_mixtures,
        "category_summary": summary_rows,
        "difficult_mix00000_speaker4": mix0_spk4,
    }
    with open(out_dir / "eval_results.json", "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print("\n=== CATEGORY SUMMARY ===")
    print(pd.DataFrame(summary_rows).to_string(index=False))
    print("\n=== DIFFICULT BENCHMARK: Org_Mix_9_Sounds/test/mix_00000.wav Speaker4 ===")
    if mix0_spk4:
        print(pd.DataFrame(mix0_spk4)[["model", "input_sisnr_db", "output_sisnr_db", "sisnri_db", "output_sisdr_db", "interf_leakage_cos2", "interf_energy_share_pct", "interf_suppression_db", "target_energy_share_pct", "target_abs_corr"]].to_string(index=False))


if __name__ == "__main__":
    main()
