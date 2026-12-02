#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DATASETS_DIR="${DATASETS_DIR:-/content/drive/MyDrive/SANADA}"
STAGE_C_CKPT="${STAGE_C_CKPT:-${SCRIPT_DIR}/../../the_actual_frontend_backend/usef tse project/backend/checkpoints/best_stage_c_sanada.pt}"
ARM_A_CKPT="${ARM_A_CKPT:-${SCRIPT_DIR}/runs/arm_a_original/best_checkpoint.pt}"
ARM_B_CKPT="${ARM_B_CKPT:-${SCRIPT_DIR}/runs/arm_b_fixed/best_checkpoint.pt}"
OUT_DIR="${OUT_DIR:-${SCRIPT_DIR}/runs/evaluation}"

python3 "${SCRIPT_DIR}/src_exp/evaluate_ab_study.py" \
  --ckpt "stage_c=${STAGE_C_CKPT}" \
  --ckpt "arm_a_original=${ARM_A_CKPT}" \
  --ckpt "arm_b_fixed=${ARM_B_CKPT}" \
  --mix-types Org_Mix_2_Sounds Org_Mix_4_Sounds Org_Mix_9_Sounds \
  --max-mixtures 0 \
  --use-vad \
  --device cuda \
  --datasets-dir "${DATASETS_DIR}" \
  --out-dir "${OUT_DIR}"
