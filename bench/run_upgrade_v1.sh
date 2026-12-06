#!/bin/bash
# v1.0.0 (b12359) checks: the opencode profile in full, then a quick pass over the others,
# then back to qwen3.8-27b-nvfp4-mtp.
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
  grep -aiE "ggml_cuda_init|found [0-9]+ CUDA|compute capability|CUDA error|unsupported|PTX|driver" "$L" | head -6 | cut -c1-200
  nvidia-smi --query-gpu=index,memory.used --format=csv,noheader | tr '\n' ' '; echo
  K=$(cat "$LS/secrets/llama-api-key.txt"); curl -s -m 5 -H "Authorization: Bearer $K" http://127.0.0.1:11435/metrics | grep -c "^llamacpp:" | xargs echo "metrics lines:"
  "$PY" validate.py "$IMG" | grep -E "^(tool|streamed|vision|ALL|SOME)" | cut -c1-200
  "$PY" regress.py 11435 20
  "$PY" mtpspeed.py nvfp4mtp_b12359
  "$PY" longctx.py nvfp4mtp_b12359
  "$PY" memgrow.py 11435 nvfp4mtp_b12359 6
fi
for p in swift-1.5-mtp flint-40b bonsai2-27b saluki-27b qwen3.6-mtp; do
  echo "=== $p $(date +%T)"; start $p || continue; sleep 5
  nvidia-smi --query-gpu=index,memory.used --format=csv,noheader | tr '\n' ' '; echo
  "$PY" validate.py "$IMG" 2>&1 | grep -E "^(tool|streamed|vision|ALL|SOME)|HTTP Error" | cut -c1-170
  BENCH_MIN_TOKENS=$([ $p = flint-40b ] && echo 8192 || echo 0) "$PY" regress.py 11435 15
done
echo "=== restoring $(date +%T)"; start qwen3.8-27b-nvfp4-mtp && echo "nvfp4-mtp running"; echo "DONE $(date +%T)"
