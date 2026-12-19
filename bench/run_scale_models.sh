#!/bin/bash
# 2026-12-19: NVFP4 files that have .scale tensors, on b13468, against qwen3.8-27b-nvfp4-mtp (b12359).
# Trial profiles listen on 127.0.0.1 only, so no other client shares the single slot.
B="$(cd "$(dirname "$0")" && pwd)"; LS="$B/.."; PY="$B/.venv/Scripts/python.exe"; export PYTHONIOENCODING=utf-8
IMG="C:/ComfyUI/ComfyUI_windows_portable/ComfyUI/output/image/edit_00001_.png"; LIVE=qwen3.8-27b-nvfp4-mtp
ll() { (cd "$LS" && cmd //c "cli\llama.cmd $*") 2>&1; }
start() {
  ll stop >/dev/null; sleep 3; local t0=$(date +%s); ll start $1 | tail -1
  while [ $(( $(date +%s) - t0 )) -lt 400 ]; do s=$(ll status | head -1)
    case "$s" in "RUNNING  profile=$1 "*) echo "load $(( $(date +%s) - t0 )) s"; return 0;; CRASHED*|STOPPED*) break;; esac; sleep 2; done
  echo "$1 did not start"; tail -25 "$(ls -t "$LS"/logs/$1_* | head -1)" | cut -c1-220; return 1
}
mem() { powershell -NoProfile -Command '$o=Get-CimInstance Win32_OperatingSystem; "RAM free {0:N1} GB | commit {1:N1}/{2:N1} GB" -f ($o.FreePhysicalMemory/1MB), (($o.TotalVirtualMemorySize-$o.FreeVirtualMemory)/1MB), ($o.TotalVirtualMemorySize/1MB)'; nvidia-smi --query-gpu=index,memory.used --format=csv,noheader | tr '\n' ' '; echo; }
restore() { trap - EXIT; echo "=== restoring $(date +%T)"; start $LIVE && "$PY" "$B/validate.py" "$IMG" 2>&1 | tail -1; echo "DONE $(date +%T)"; }
trap restore EXIT; trap 'exit 1' INT TERM
cd "$B"
for pair in esatapedico:qwen3.8-27b-esatapedico utautako:qwen3.8-27b-utautako; do
  l=${pair%%:*}_b13468; echo "=== $l $(date +%T)"; start ${pair#*:} || continue; mem
  "$PY" validate.py "$IMG" 2>&1 | grep -E "^(tool|streamed|vision|ALL|SOME)|Error" | cut -c1-200
  "$PY" regress.py 11435 20
  "$PY" mtpspeed.py $l; "$PY" longctx.py $l; "$PY" memgrow.py 11435 $l 6; mem
  "$PY" thai.py $l
  "$PY" bench.py $l thai 2>&1 | tail -3; echo "--- $l end $(date +%T)"
  # Tuning: -ub mainly moves prefill (longctx), the draft depth mainly moves decode (mtpspeed).
  for cfg in "1024 3" "2048 4"; do
    set -- $cfg; t=${l}_ub$1_n$2; echo "=== $t $(date +%T)"
    "$PY" set_trial.py ${pair#*:} $1 $2 && start ${pair#*:} && { mem; "$PY" mtpspeed.py $t; "$PY" longctx.py $t; mem; }
  done
  "$PY" set_trial.py ${pair#*:} 512 2
done
