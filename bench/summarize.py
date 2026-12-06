"""Print the comparison table from results/*.jsonl (and save summary.json)."""
import json
import os
import statistics as st

HERE = os.path.dirname(os.path.abspath(__file__))
LABELS = ['qwen38v3', 'bartowski', 'ggmlorg', 'nvfp4', 'saluki', 'bonsai']
GROUPS = [
    ('bfcl', lambda d: d['suite'].startswith('bfcl')),
    ('  bfcl_simple', lambda d: d['suite'] == 'bfcl_simple'),
    ('  bfcl_multiple', lambda d: d['suite'] == 'bfcl_multiple'),
    ('  bfcl_parallel', lambda d: d['suite'] == 'bfcl_parallel'),
    ('  bfcl_parallel_multiple', lambda d: d['suite'] == 'bfcl_parallel_multiple'),
    ('  bfcl_irrelevance', lambda d: d['suite'] == 'bfcl_irrelevance'),
    ('mmlupro', lambda d: d['suite'] == 'mmlupro'),
    ('thai', lambda d: d['suite'] == 'thai'),
    ('  thai_onet', lambda d: d['suite'] == 'thai' and d.get('exam') == 'onet'),
    ('  thai_tgat', lambda d: d['suite'] == 'thai' and d.get('exam') == 'tgat'),
    ('  thai_a_level', lambda d: d['suite'] == 'thai' and d.get('exam') == 'a_level'),
    ('gsm8k', lambda d: d['suite'] == 'gsm8k'),
    ('humaneval', lambda d: d['suite'] == 'humaneval'),
    ('think', lambda d: d['suite'] == 'think'),
]


def load(label):
    p = os.path.join(HERE, 'results', f'{label}.jsonl')
    return [json.loads(l) for l in open(p, encoding='utf-8')] if os.path.exists(p) else []


data = {l: load(l) for l in LABELS}
summary = {}
print(f"{'':26}" + ''.join(f'{l:>11}' for l in LABELS))
for name, f in GROUPS:
    row = []
    for l in LABELS:
        items = [d for d in data[l] if f(d)]
        if items:
            ok = sum(bool(d['ok']) for d in items)
            summary.setdefault(l, {})[name.strip()] = {'ok': ok, 'n': len(items)}
            row.append(f'{ok}/{len(items)} {100 * ok / len(items):5.1f}%')
        else:
            row.append('-')
    print(f'{name:26}' + ''.join(f'{c:>11}' for c in row))

print()
for l in LABELS:
    gen = [d['timings']['predicted_per_second'] for d in data[l] if d['suite'] in ('gsm8k', 'humaneval') and d.get('timings', {}).get('predicted_per_second')]
    pp = [d['timings']['prompt_per_second'] for d in data[l] if d['suite'].startswith('bfcl') and d.get('timings', {}).get('prompt_n', 0) > 300]
    think = [d for d in data[l] if d['suite'] == 'think']
    errors = sum(1 for d in data[l] if d.get('error'))
    bad_json = sum(1 for d in data[l] if d.get('bad_json'))
    cut = sum(1 for d in data[l] if d.get('finish') == 'length')
    s = {'gen_tok_s': round(st.median(gen), 1) if gen else None, 'prompt_tok_s': round(st.median(pp)) if pp else None,
         'think_avg_tokens': round(st.mean(d['tokens'] for d in think if d.get('tokens'))) if think else None,
         'think_avg_seconds': round(st.mean(d['seconds'] for d in think)) if think else None,
         'gsm8k_avg_tokens': round(st.mean(d['tokens'] for d in data[l] if d['suite'] == 'gsm8k' and d.get('tokens'))) if any(d['suite'] == 'gsm8k' for d in data[l]) else None,
         'http_errors': errors, 'bad_tool_json': bad_json, 'hit_max_tokens': cut}
    summary.setdefault(l, {})['_perf'] = s
    print(l, s)
json.dump(summary, open(os.path.join(HERE, 'summary.json'), 'w'), indent=1)
