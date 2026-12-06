"""Long-prompt speed: prefill (pp) and generation (tg) at ~8k and ~32k tokens of context.

A unique nonce goes first so llama-server cannot reuse a cached prefix.
Usage: python longctx.py <label>   -> results/<label>.longctx.json
"""
import json
import os
import sys
import time
import uuid
import urllib.request

import pyarrow.parquet as pq

HERE = os.path.dirname(os.path.abspath(__file__))
URL = 'http://127.0.0.1:11435/v1/chat/completions'
KEY = open(r'C:\Users\Rockman\Documents\llama-stroller\secrets\llama-api-key.txt').read().strip()

# Real code as filler (HumanEval prompts + solutions), like an agent harness pasting files.
rows = pq.read_table(os.path.join(HERE, 'data', 'humaneval.parquet')).to_pylist()
corpus = '\n\n'.join(r['prompt'] + r['canonical_solution'] for r in rows)


def run(target_tokens):
    text = (corpus * 10)[: target_tokens * 3]   # ~3 chars/token for code, trimmed by the server count below
    msgs = [{'role': 'user', 'content': f'[{uuid.uuid4()}]\n{text}\n\nSummarise what this code base contains in 5 bullet points.'}]
    body = {'messages': msgs, 'max_tokens': 128, 'temperature': 0, 'chat_template_kwargs': {'enable_thinking': False}}
    req = urllib.request.Request(URL, json.dumps(body).encode(), {'Content-Type': 'application/json', 'Authorization': 'Bearer ' + KEY})
    t = time.time()
    r = json.load(urllib.request.urlopen(req, timeout=3600))
    tm = r['timings']
    return {'prompt_tokens': tm['prompt_n'], 'pp_tok_s': round(tm['prompt_per_second'], 1), 'tg_tok_s': round(tm['predicted_per_second'], 1),
            'gen_tokens': tm['predicted_n'], 'wall_s': round(time.time() - t, 1)}


out = {}
for n in (8000, 32000):
    out[n] = run(n)
    print(sys.argv[1], out[n], flush=True)
json.dump(out, open(os.path.join(HERE, 'results', f'{sys.argv[1]}.longctx.json'), 'w'), indent=1)
