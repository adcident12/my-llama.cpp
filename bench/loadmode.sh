#!/bin/bash
# RAM/commit/load time/speed of qwen3.8-27b-nvfp4-mtp under each --load-mode, then restore the profile.
B="$(cd "$(dirname "$0")" && pwd)"; LS="$B/.."; export PYTHONIOENCODING=utf-8; ARGS=$(cat "$B/nvargs_v1.txt")
mem() { powershell -NoProfile -Command "\$c=(Get-Counter '\Process(llama-server)\Working Set','\Process(llama-server)\Working Set - Private','\Process(llama-server)\Private Bytes').CounterSamples; \$o=Get-CimInstance Win32_OperatingSystem; 'WS {0:N2} GB | private WS {1:N2} GB | private bytes {2:N2} GB | system free RAM {3:N2} GB | system commit {4:N2} GB' -f (\$c[0].CookedValue/1GB),(\$c[1].CookedValue/1GB),(\$c[2].CookedValue/1GB),(\$o.FreePhysicalMemory/1MB),((\$o.TotalVirtualMemorySize-\$o.FreeVirtualMemory)/1MB)"; }
(cd "$LS" && cmd //c "cli\llama.cmd stop") >/dev/null 2>&1; sleep 6
for mode in auto none dio; do
  taskkill //F //IM llama-server.exe >/dev/null 2>&1; sleep 5
  t0=$(date +%s)
  (cd /c/llama.cpp && ./llama-server.exe $ARGS --load-mode $mode > "$B/loadmode_$mode.log" 2>&1 &)
  ok=0; for i in $(seq 200); do sleep 2; curl -s -m 2 http://127.0.0.1:11436/health | grep -q ok && { ok=1; break; }; grep -q "exiting due\|error loading" "$B/loadmode_$mode.log" && break; done
  echo "=== $mode: loaded=$ok in $(( $(date +%s) - t0 )) s"
  [ $ok = 1 ] || { tail -5 "$B/loadmode_$mode.log" | cut -c1-200; continue; }
  sleep 20; echo -n "  idle:    "; mem
  "$B/.venv/Scripts/python.exe" "$B/longctx_11436.py" lm_$mode | sed 's/^/  /'
  echo -n "  after 8k: "; mem
done
taskkill //F //IM llama-server.exe >/dev/null 2>&1; sleep 5
(cd "$LS" && cmd //c "cli\llama.cmd start qwen3.8-27b-nvfp4-mtp") 2>&1 | tail -1
for i in $(seq 120); do sleep 5; (cd "$LS" && cmd //c "cli\llama.cmd status") 2>/dev/null | grep -q "^RUNNING" && break; done
echo "DONE restored $(date +%T)"
