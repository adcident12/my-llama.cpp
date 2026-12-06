#!/bin/bash
B="$(cd "$(dirname "$0")" && pwd)"; LS="$B/.."; PY="$B/.venv/Scripts/python.exe"; export PYTHONIOENCODING=utf-8
IMG="C:/ComfyUI/ComfyUI_windows_portable/ComfyUI/output/image/edit_00001_.png"
mem() { powershell -NoProfile -Command "\$c=(Get-Counter '\Process(llama-server)\Working Set','\Process(llama-server)\Private Bytes').CounterSamples; \$o=Get-CimInstance Win32_OperatingSystem; 'llama WS {0:N2} GB | llama commit {1:N2} GB | free RAM {2:N2} GB | system commit {3:N2}/{4:N2} GB' -f (\$c[0].CookedValue/1GB),(\$c[1].CookedValue/1GB),(\$o.FreePhysicalMemory/1MB),((\$o.TotalVirtualMemorySize-\$o.FreeVirtualMemory)/1MB),(\$o.TotalVirtualMemorySize/1MB)"; }
start() {
  (cd "$LS" && cmd //c "cli\llama.cmd stop") >/dev/null 2>&1; sleep 5; t0=$(date +%s)
  (cd "$LS" && cmd //c "cli\llama.cmd start $1") >/dev/null 2>&1
  for i in $(seq 120); do sleep 3; (cd "$LS" && cmd //c "cli\llama.cmd status") 2>/dev/null | grep -q "^RUNNING  profile=$1" && { echo "  loaded in $(( $(date +%s)-t0 )) s"; return 0; }; (cd "$LS" && cmd //c "cli\llama.cmd status") 2>/dev/null | grep -qE "^(CRASHED|STOPPED)" && break; done
  echo "  $1 did not start"; tail -8 "$(ls -t "$LS"/logs/$1_* | head -1)" | cut -c1-200; return 1
}
cd "$B"
for p in bonsai2-27b bonsai2-27b-prism qwen3.8-27b-nvfp4-mtp; do
  echo "=== $p"; start $p || continue; sleep 15; echo -n "  "; mem
  "$PY" validate.py "$IMG" | grep -E "^(tool|streamed|vision|ALL|SOME)" | cut -c1-110
  "$PY" regress.py 11435 10
done
"$PY" longctx.py nvfp4mtp_dio
echo -n "  after 30k: "; mem
echo DONE
