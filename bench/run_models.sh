#!/bin/bash
# Waits for the upgrade check, then runs the full suite on new models and on the current
# opencode profile (same build, same settings). Finishes on qwen3.8-27b-nvfp4-mtp.
B="$(cd "$(dirname "$0")" && pwd)"; LS="$B/.."; PY="$B/.venv/Scripts/python.exe"; export PYTHONIOENCODING=utf-8
IMG="C:/ComfyUI/ComfyUI_windows_portable/ComfyUI/output/image/edit_00001_.png"
grep -q "^DONE" "$B/upgrade_check.log" || exit 1
start() {
  (cd "$LS" && cmd //c "cli\llama.cmd status") 2>/dev/null | grep -q "^RUNNING  profile=$1 " && return 0
  (cd "$LS" && cmd //c "cli\llama.cmd stop") >/dev/null 2>&1; sleep 5
  (cd "$LS" && cmd //c "cli\llama.cmd start $1") 2>&1 | tail -1
  for i in $(seq 1 120); do sleep 5; (cd "$LS" && cmd //c "cli\llama.cmd status") 2>/dev/null | grep -q "^RUNNING  profile=$1" && return 0; (cd "$LS" && cmd //c "cli\llama.cmd status") 2>/dev/null | grep -qE "^(CRASHED|STOPPED)" && break; done
  echo "$1 did not start"; return 1
}
cd "$B"
run() { # label profile suites...
  label=$1; profile=$2; shift 2
  echo "=== $label ($profile) $(date +%T)"
  start $profile || return
  sleep 5
  nvidia-smi --query-gpu=index,memory.used --format=csv,noheader | tee "results/$label.vram.txt"
  "$PY" validate.py "$IMG" 2>&1 | tee "results/$label.validate.txt" | grep -E "^(tool|streamed|vision|ALL|SOME)" | cut -c1-200
  "$PY" regress.py 11435 20
  "$PY" bench.py $label "$@"
  "$PY" longctx.py $label
  "$PY" memgrow.py 11435 $label 6
}
# Flint's template cannot turn thinking off, so it needs room to reason, and the one-letter
# grammar suites (mmlupro, thai) cannot measure it.
export BENCH_MIN_TOKENS=8192
run flint flint-40b bfcl gsm8k humaneval think mc_think
unset BENCH_MIN_TOKENS
run swift15mtp swift-1.5-mtp bfcl mmlupro thai gsm8k humaneval think mc_think
# The profile opencode uses, same thinking-on suite on the same build.
run nvfp4mtp qwen3.8-27b-nvfp4-mtp mc_think
echo "=== restoring qwen3.8-27b-nvfp4-mtp $(date +%T)"
start qwen3.8-27b-nvfp4-mtp && echo "nvfp4-mtp running"
echo "DONE $(date +%T)"
