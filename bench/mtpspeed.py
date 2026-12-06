"""Decode speed with speculative decoding: the same 15 GSM8K problems (greedy, thinking off).
Reports tok/s and draft acceptance from llama-server's timings, plus accuracy as a sanity check."""
import json
import os
import statistics as st
import sys

import bench

items = bench.gsm8k_items()[:15]
out = []
for it in items:
    r = bench.run_gsm8k(it)
    t = r.get('timings', {})
    out.append({'ok': r['ok'], 'tok_s': t.get('predicted_per_second'), 'draft_n': t.get('draft_n', 0), 'accepted': t.get('draft_n_accepted', 0)})
dn = sum(o['draft_n'] for o in out)
res = {'tok_s_median': round(st.median(o['tok_s'] for o in out), 1), 'acceptance': round(sum(o['accepted'] for o in out) / dn, 3) if dn else None,
       'correct': sum(o['ok'] for o in out), 'n': len(out)}
print(sys.argv[1], res, flush=True)
json.dump(res, open(os.path.join(bench.HERE, 'results', f'{sys.argv[1]}.mtpspeed.json'), 'w'))
