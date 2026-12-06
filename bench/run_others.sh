#!/bin/bash
# After run_models: the other daily profiles on the new builds, then back to the opencode profile.
B="$(cd "$(dirname "$0")" && pwd)"; LS="$B/.."; PY="$B/.venv/Scripts/python.exe"; export PYTHONIOENCODING=utf-8
IMG="C:/ComfyUI/ComfyUI_windows_portable/ComfyUI/output/image/edit_00001_.png"
until grep -q "^DONE" "$B/run_models.log"; do sleep 20; done
start() {
  (cd "$LS" && cmd //c "cli\llama.cmd stop") >/dev/null 2>&1; sleep 5
  (cd "$LS" && cmd //c "cli\llama.cmd start $1") 2>&1 | tail -1
  for i in $(seq 1 120); do sleep 5; (cd "$LS" && cmd //c "cli\llama.cmd status") 2>/dev/null | grep -q "^RUNNING  profile=$1" && return 0; (cd "$LS" && cmd //c "cli\llama.cmd status") 2>/dev/null | grep -qE "^(CRASHED|STOPPED)" && break; done
  echo "$1 did not start"; return 1
}
cd "$B"
for p in bonsai2-27b bonsai2-27b-prism saluki-27b qwen3.6-mtp; do
  echo "=== $p $(date +%T)"; start $p || continue; sleep 5
  nvidia-smi --query-gpu=memory.used --format=csv,noheader | tr '\n' ' '; echo
  "$PY" validate.py "$IMG" | cut -c1-170
  "$PY" regress.py 11435 15
done
echo "=== restoring"; start qwen3.8-27b-nvfp4-mtp && echo "nvfp4-mtp running"; echo "DONE $(date +%T)"
