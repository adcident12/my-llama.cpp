#!/bin/bash
# Commit growth with --load-mode dio and N context checkpoints (v1.0.0 refcounts them, #30137).
B="$(cd "$(dirname "$0")" && pwd)"; LS="$B/.."; export PYTHONIOENCODING=utf-8
ARGS=$(cat "$B/nvargs_v1.txt" | sed 's/--ctx-checkpoints 4/--ctx-checkpoints CKPT/')
(cd "$LS" && cmd //c "cli\llama.cmd stop") >/dev/null 2>&1; sleep 6
for n in 8; do
  taskkill //F //IM llama-server.exe >/dev/null 2>&1; sleep 5
  (cd /c/llama.cpp && ./llama-server.exe ${ARGS/CKPT/$n} --load-mode dio > "$B/ckpt_$n.log" 2>&1 &)
  for i in $(seq 120); do sleep 2; curl -s -m 2 http://127.0.0.1:11436/health | grep -q ok && break; done
  echo "=== ctx-checkpoints $n"
  ( while sleep 3; do c=$(powershell -NoProfile -Command "\$o=Get-CimInstance Win32_OperatingSystem; [int](((\$o.TotalVirtualMemorySize-\$o.FreeVirtualMemory)/1MB))"); [ "${c:-0}" -ge 40 ] && { echo "  WATCHDOG: system commit ${c} GB, stopped"; taskkill //F //IM llama-server.exe >/dev/null 2>&1; break; }; tasklist | grep -q llama-server || break; done ) &
  "$B/.venv/Scripts/python.exe" "$B/memgrow.py" 11436 ckpt$n 11
  kill %1 2>/dev/null
  grep -ac "checkpoint" "$B/ckpt_$n.log" | xargs echo "  checkpoint log lines:"
done
taskkill //F //IM llama-server.exe >/dev/null 2>&1; sleep 5
(cd "$LS" && cmd //c "cli\llama.cmd start qwen3.8-27b-nvfp4-mtp") 2>&1 | tail -1
for i in $(seq 120); do sleep 5; (cd "$LS" && cmd //c "cli\llama.cmd status") 2>/dev/null | grep -q "^RUNNING" && break; done
echo "DONE restored $(date +%T)"
