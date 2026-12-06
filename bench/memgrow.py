"""Reproduce opencode-style growth: one conversation whose prompt grows ~8k tokens per turn.
After each turn print llama-server's committed memory (private bytes).
Usage: python memgrow.py <port> <label> [turns]"""
import json
import os
import subprocess
import sys
import urllib.request
import uuid

import pyarrow.parquet as pq

PORT, LABEL = sys.argv[1], sys.argv[2]
TURNS = int(sys.argv[3]) if len(sys.argv) > 3 else 11
KEY = open(r'C:\Users\Rockman\Documents\llama-stroller\secrets\llama-api-key.txt').read().strip()
HERE = os.path.dirname(os.path.abspath(__file__))
rows = pq.read_table(os.path.join(HERE, 'data', 'humaneval.parquet')).to_pylist()
corpus = '\n\n'.join(r['prompt'] + r['canonical_solution'] for r in rows) * 20
CHUNK = 24000   # characters, ~8k tokens of code


def commit_gb():
    out = subprocess.run(['powershell', '-NoProfile', '-Command',
                          "(Get-Process llama-server | Measure-Object PrivateMemorySize64 -Sum).Sum"], capture_output=True, text=True).stdout
    return round(int(out.strip() or 0) / 1e9, 1)


msgs = [{'role': 'system', 'content': f'[{uuid.uuid4()}] You are a coding agent. Answer briefly.'}]
pos = 0
for turn in range(TURNS):
    msgs.append({'role': 'user', 'content': f'File part {turn}:\n{corpus[pos:pos + CHUNK]}\n\nReply with one line: how many functions are in this part?'})
    pos += CHUNK
    body = {'messages': msgs, 'max_tokens': 48, 'temperature': 0, 'chat_template_kwargs': {'enable_thinking': False}}
    req = urllib.request.Request(f'http://127.0.0.1:{PORT}/v1/chat/completions', json.dumps(body).encode(),
                                 {'Content-Type': 'application/json', 'Authorization': 'Bearer ' + KEY})
    try:
        r = json.load(urllib.request.urlopen(req, timeout=1800))
    except Exception as e:
        print(f'{LABEL} turn {turn}: ERROR {e} | commit {commit_gb()} GB', flush=True)
        break
    msgs.append({'role': 'assistant', 'content': r['choices'][0]['message'].get('content') or ''})
    t = r['timings']
    print(f"{LABEL} turn {turn}: ctx {t['prompt_n'] + t.get('cache_n', 0):>6} tok (new {t['prompt_n']:>5}) | commit {commit_gb():>5} GB", flush=True)
