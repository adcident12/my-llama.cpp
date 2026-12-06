#!/bin/bash
B="$(cd "$(dirname "$0")" && pwd)"
export PYTHONIOENCODING=utf-8
ARGS=$(cat "$B/nvargs.txt")
run() {
  label=$1; shift
  taskkill //F //IM llama-server.exe >/dev/null 2>&1; sleep 4
  (cd /c/llama.cpp && ./llama-server.exe $ARGS "$@" > "$B/mem_$label.log" 2>&1 &)
  for i in $(seq 90); do sleep 3; curl -s -m 2 http://127.0.0.1:11436/health | grep -q ok && break; done
  echo "=== $label ($*)"
  # Watchdog: stop before the machine runs out of commit.
  ( while sleep 2; do c=$(powershell -NoProfile -Command "[int]((Get-Process llama-server -ErrorAction SilentlyContinue | Measure-Object PrivateMemorySize64 -Sum).Sum/1GB)"); [ "${c:-0}" -gt 32 ] && { echo "$label WATCHDOG: commit ${c} GB, killed"; taskkill //F //IM llama-server.exe >/dev/null 2>&1; break; }; tasklist | grep -q llama-server || break; done ) &
  "$B/.venv/Scripts/python.exe" "$B/memgrow.py" 11436 $label 11
  kill %1 2>/dev/null
}
cd /c/Users/Rockman/Documents/llama-stroller && cmd //c "cli\llama.cmd stop" >/dev/null 2>&1
run A_default
run B_cacheram0 --cache-ram 0
run C_cacheram0_ckpt4 --cache-ram 0 --ctx-checkpoints 4
taskkill //F //IM llama-server.exe >/dev/null 2>&1
echo DONE
