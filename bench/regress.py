"""Regression check after an upgrade: benchmark-order tool calls with thinking off, watching for
garbage. A one-question test passes on prism-b10772, which breaks after ~5 of these.
Usage: python regress.py [port] [n]"""
import sys

import bench

if len(sys.argv) > 1:
    bench.URL = f'http://127.0.0.1:{sys.argv[1]}/v1/chat/completions'
n = int(sys.argv[2]) if len(sys.argv) > 2 else 20
ok = bad = 0
for i, item in enumerate(bench.bfcl_items()[:n]):
    r = bench.run_bfcl(item)
    p = bench.chat([{'role': 'user', 'content': 'What is the capital of France? One short sentence.'}], max_tokens=30)
    # Slashes only: an empty reply just means a model that always thinks ran out of tokens.
    garbage = '///' in (r.get('content') or '') + (p.get('content') or '') + (p.get('reasoning') or '')
    ok += bool(r['ok'])
    bad += garbage
    if garbage:
        print(i, item[1], 'GARBAGE', repr((r.get('content') or '')[:40]), repr((p.get('content') or '')[:40]), flush=True)
print(f'{n} requests: {ok} correct tool calls, {bad} garbled', flush=True)
