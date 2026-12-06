#!/bin/bash
# After an upgrade: validate + regression + speed + commit growth on the main profile, then the Prism fork.
B="$(cd "$(dirname "$0")" && pwd)"; LS="$B/.."; PY="$B/.venv/Scripts/python.exe"; export PYTHONIOENCODING=utf-8
IMG="C:/ComfyUI/ComfyUI_windows_portable/ComfyUI/output/image/edit_00001_.png"
cd "$LS"
cmd //c "cli\llama.cmd start qwen3.8-27b-nvfp4-mtp" 2>&1 | tail -1
for i in $(seq 1 120); do sleep 5; cmd //c "cli\llama.cmd status" 2>/dev/null | grep -q "^RUNNING" && break; done
sleep 5; cd "$B"
echo "=== nvfp4-mtp on b11960"; nvidia-smi --query-gpu=memory.used --format=csv,noheader | tr '\n' ' '; echo
"$PY" validate.py "$IMG" | cut -c1-200
"$PY" regress.py 11435 20
"$PY" mtpspeed.py nvfp4mtp_b11960
"$PY" longctx.py nvfp4mtp_b11960
"$PY" memgrow.py 11435 nvfp4mtp_b11960 6
cd "$LS"; cmd //c "cli\llama.cmd stop" >/dev/null 2>&1; sleep 5
echo "=== prism-b12128 on bonsai (fresh extract, not installed)"
T=/c/llama.cpp-prism/_test-b12128; mkdir -p $T; unzip -oq /c/llama.cpp-prism/_dl/bin-b12128.zip -d $T; unzip -oq /c/llama.cpp-prism/_dl/cudart-13.3-b12128.zip -d $T
ARGS=$(python3 -c "
import json;c=json.load(open('config.json',encoding='utf-8'));p=c['profiles']['bonsai2-27b-prism']
print('-m',p['modelsDir'].replace(chr(92),'/')+'/'+p['model'],'--host 127.0.0.1 --port 11436 -ngl 999 -c',p['ctxSize'],'-fa on -ctk q8_0 -ctv q8_0 --parallel 1',p['extraArgs'].replace(chr(92),'/'))")
(cd $T && ./llama-server.exe $ARGS > "$B/prism_b12128.log" 2>&1 &)
for i in $(seq 60); do sleep 3; curl -s -m 2 http://127.0.0.1:11436/health | grep -q ok && break; done
$T/llama-server.exe --version 2>&1 | tail -2 | head -1
cd "$B"; "$PY" regress.py 11436 20
taskkill //F //IM llama-server.exe >/dev/null 2>&1; sleep 3
cd "$LS"; cmd //c "cli\llama.cmd start qwen3.8-27b-nvfp4-mtp" 2>&1 | tail -1
echo "DONE $(date +%T)"
