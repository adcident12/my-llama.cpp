#!/bin/bash
# First start of qwen4-35b-a3b (b13026, mmap + lazy PLE), 2026-12-06. Restores nvfp4-mtp at the end.
B="$(cd "$(dirname "$0")" && pwd)"; LS="$B/.."; PY="$B/.venv/Scripts/python.exe"; export PYTHONIOENCODING=utf-8
IMG="C:/ComfyUI/ComfyUI_windows_portable/ComfyUI/output/image/edit_00001_.png"
start() {
  (cd "$LS" && cmd //c "cli\llama.cmd stop") >/dev/null 2>&1; sleep 5
  (cd "$LS" && cmd //c "cli\llama.cmd start $1") 2>&1 | tail -1
  for i in $(seq 1 120); do sleep 5; (cd "$LS" && cmd //c "cli\llama.cmd status") 2>/dev/null | grep -q "^RUNNING  profile=$1" && return 0; (cd "$LS" && cmd //c "cli\llama.cmd status") 2>/dev/null | grep -qE "^(CRASHED|STOPPED)" && break; done
  echo "$1 did not start"; tail -25 "$(ls -t "$LS"/logs/$1_* | head -1)" | cut -c1-200; return 1
}
mem() { powershell -NoProfile -Command '$o=Get-CimInstance Win32_OperatingSystem; $p=Get-Process llama-server -ErrorAction SilentlyContinue; "RAM free {0:N1} GB | commit {1:N1}/{2:N1} GB | llama-server WS {3:N1} GB" -f ($o.FreePhysicalMemory/1MB), (($o.TotalVirtualMemorySize-$o.FreeVirtualMemory)/1MB), ($o.TotalVirtualMemorySize/1MB), ($p.WorkingSet64/1GB)'; }
cd "$B"
echo "=== qwen4-35b-a3b $(date +%T)"
T0=$(date +%s)
if start qwen4-35b-a3b; then
  echo "load time ~$(( $(date +%s) - T0 )) s"
  sleep 5; L=$(ls -t "$LS"/logs/qwen4-35b-a3b_* | head -1)
  grep -aiE "build|lazy|per_layer|mtp|draft|CUDA error|unsupported|warn" "$L" | head -20 | cut -c1-200
  nvidia-smi --query-gpu=index,memory.used --format=csv,noheader | tr '\n' ' '; echo; mem
  "$PY" validate.py "$IMG" 2>&1 | grep -E "^(tool|streamed|vision|ALL|SOME)|Error" | cut -c1-200
  "$PY" regress.py 11435 20
  "$PY" mtpspeed.py qwen4_b13026
  mem
  "$PY" longctx.py qwen4_b13026
  mem
  "$PY" memgrow.py 11435 qwen4_b13026 6
  mem
  grep -aE "draft acceptance|accept" "$L" | tail -3 | cut -c1-200
fi
echo "=== restoring $(date +%T)"; start qwen3.8-27b-nvfp4-mtp && echo "nvfp4-mtp running"; echo "DONE $(date +%T)"
