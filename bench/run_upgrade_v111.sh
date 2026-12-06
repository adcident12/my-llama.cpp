#!/bin/bash
# v1.1.1 (b13026) checks on the opencode profile only (owner's choice, 2026-12-06); compare with
# the b12359 block in upgrade_v1.log.
B="$(cd "$(dirname "$0")" && pwd)"; LS="$B/.."; PY="$B/.venv/Scripts/python.exe"; export PYTHONIOENCODING=utf-8
IMG="C:/ComfyUI/ComfyUI_windows_portable/ComfyUI/output/image/edit_00001_.png"
start() {
  (cd "$LS" && cmd //c "cli\llama.cmd stop") >/dev/null 2>&1; sleep 5
  (cd "$LS" && cmd //c "cli\llama.cmd start $1") 2>&1 | tail -1
  for i in $(seq 1 120); do sleep 5; (cd "$LS" && cmd //c "cli\llama.cmd status") 2>/dev/null | grep -q "^RUNNING  profile=$1" && return 0; (cd "$LS" && cmd //c "cli\llama.cmd status") 2>/dev/null | grep -qE "^(CRASHED|STOPPED)" && break; done
  echo "$1 did not start"; tail -25 "$(ls -t "$LS"/logs/$1_* | head -1)" | cut -c1-200; return 1
}
cd "$B"
echo "=== qwen3.8-27b-nvfp4-mtp $(date +%T)"
if start qwen3.8-27b-nvfp4-mtp; then
  sleep 5; L=$(ls -t "$LS"/logs/qwen3.8-27b-nvfp4-mtp_* | head -1)
  grep -aiE "build|ggml_cuda_init|found [0-9]+ CUDA|compute capability|CUDA error|unsupported|PTX" "$L" | head -6 | cut -c1-200
  nvidia-smi --query-gpu=index,memory.used --format=csv,noheader | tr '\n' ' '; echo
  K=$(cat "$LS/secrets/llama-api-key.txt"); curl -s -m 5 -H "Authorization: Bearer $K" http://127.0.0.1:11435/metrics | grep -c "^llamacpp:" | xargs echo "metrics lines:"
  "$PY" validate.py "$IMG" | grep -E "^(tool|streamed|vision|ALL|SOME)" | cut -c1-200
  "$PY" regress.py 11435 20
  "$PY" mtpspeed.py nvfp4mtp_b13026
  "$PY" longctx.py nvfp4mtp_b13026
  "$PY" memgrow.py 11435 nvfp4mtp_b13026 6
fi
echo "DONE $(date +%T)"
