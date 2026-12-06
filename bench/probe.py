"""Which setting makes the running model emit garbage? Same simple question, four ways."""
import json
import sys
import urllib.request

URL = 'http://127.0.0.1:11435/v1/chat/completions'
KEY = open(r'C:\Users\Rockman\Documents\llama-stroller\secrets\llama-api-key.txt').read().strip()
Q = [{'role': 'user', 'content': 'What is the capital of France? Answer in one short sentence.'}]

for name, extra in [
    ('thinking off, temp 0', {'temperature': 0, 'chat_template_kwargs': {'enable_thinking': False}}),
    ('thinking off, default sampling', {'chat_template_kwargs': {'enable_thinking': False}}),
    ('thinking on, temp 0', {'temperature': 0}),
    ('thinking on, default sampling', {}),
]:
    body = {'messages': Q, 'max_tokens': int(sys.argv[1]) if len(sys.argv) > 1 else 1500, **extra}
    req = urllib.request.Request(URL, json.dumps(body).encode(), {'Content-Type': 'application/json', 'Authorization': 'Bearer ' + KEY})
    m = json.load(urllib.request.urlopen(req, timeout=600))['choices'][0]['message']
    print(f'{name:32} content={m.get("content", "")[:90]!r} reasoning_len={len(m.get("reasoning_content") or "")}')
