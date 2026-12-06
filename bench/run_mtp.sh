#!/bin/bash
B="$(cd "$(dirname "$0")" && pwd)"
LS=/c/Users/Rockman/Documents/llama-stroller
PY="$B/.venv/Scripts/python.exe"
export PYTHONIOENCODING=utf-8
IMG="C:/ComfyUI/ComfyUI_windows_portable/ComfyUI/output/image/edit_00001_.png"
start() {
  (cd $LS && cmd //c "cli\llama.cmd status") 2>/dev/null | grep -q "^RUNNING  profile=$1 " && return 0
  (cd $LS && cmd //c "cli\llama.cmd stop") >/dev/null 2>&1; sleep 5
  (cd $LS && cmd //c "cli\llama.cmd start $1") 2>&1 | tail -1
  for i in $(seq 1 120); do sleep 5; (cd $LS && cmd //c "cli\llama.cmd status") 2>/dev/null | grep -q "^RUNNING  profile=$1" && return 0; done
  echo "$1 did not start"; return 1
}
for pair in "nvfp4mtp:qwen3.8-27b-nvfp4-mtp" "qwen38v3mtp:qwen3.8-27b-v3-mtp"; do
  label=${pair%%:*}; profile=${pair#*:}
  echo "=== $label $(date +%T)"
  start $profile || continue; sleep 5
  nvidia-smi --query-gpu=index,memory.used --format=csv,noheader | tee "$B/results/$label.vram.txt"
  "$PY" "$B/validate.py" "$IMG" | tail -1
  (cd "$B" && "$PY" mtpspeed.py $label)
  "$PY" "$B/longctx.py" $label
done
echo "=== restoring bonsai2-27b $(date +%T)"; start bonsai2-27b && echo "bonsai2-27b running"; echo "DONE $(date +%T)"
