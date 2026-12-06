"""Same-questions benchmark for local llama-server models (OpenAI API).

Usage: python bench.py <label> [suite ...]
Suites: bfcl mmlupro thai gsm8k humaneval think   (default: all)
Results append to results/<label>.jsonl (one line per item) so a crash resumes.
"""
import json
import os
import random
import re
import subprocess
import sys
import tempfile
import time
import urllib.request

import pyarrow.parquet as pq

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, 'data')
URL = 'http://127.0.0.1:11435/v1/chat/completions'
KEY = open(r'C:\Users\Rockman\Documents\llama-stroller\secrets\llama-api-key.txt').read().strip()

N = {'bfcl_simple': 40, 'bfcl_multiple': 30, 'bfcl_parallel': 30, 'bfcl_parallel_multiple': 20,
     'bfcl_irrelevance': 30, 'mmlupro_per_cat': 10, 'gsm8k': 60, 'humaneval': 50, 'think': 6}


def chat(messages, tools=None, max_tokens=512, thinking=False, grammar=None):
    # For models whose template cannot turn thinking off (Flint): room to finish reasoning.
    # Grammar-constrained answers are unaffected, they cannot reason at all.
    if not grammar:
        max_tokens = max(max_tokens, int(os.environ.get('BENCH_MIN_TOKENS', 0)))
    body = {'messages': messages, 'max_tokens': max_tokens, 'temperature': 0, 'seed': 0,
            'chat_template_kwargs': {'enable_thinking': thinking}}
    if tools:
        body['tools'] = tools
    if grammar:
        body['grammar'] = grammar
    req = urllib.request.Request(URL, json.dumps(body).encode(), {'Content-Type': 'application/json', 'Authorization': 'Bearer ' + KEY})
    t = time.time()
    try:
        r = json.load(urllib.request.urlopen(req, timeout=1800))
    except urllib.error.HTTPError as e:
        return {'error': f'HTTP {e.code}: {e.read().decode(errors="replace")[:300]}', 'seconds': time.time() - t}
    m = r['choices'][0]['message']
    return {'content': m.get('content') or '', 'reasoning': m.get('reasoning_content') or '', 'tool_calls': m.get('tool_calls') or [],
            'finish': r['choices'][0].get('finish_reason'), 'usage': r.get('usage', {}), 'timings': r.get('timings', {}),
            'seconds': time.time() - t}


# ---------- BFCL (Berkeley Function Calling Leaderboard v3, AST-style checker) ----------

def load_jsonl(path):
    return [json.loads(x) for x in open(path, encoding='utf-8') if x.strip()]


TYPE_MAP = {'dict': 'object', 'float': 'number', 'tuple': 'array', 'integer': 'integer', 'string': 'string',
            'boolean': 'boolean', 'array': 'array', 'number': 'number', 'object': 'object'}


def fix_schema(s):
    if isinstance(s, dict):
        out = {}
        for k, v in s.items():
            if k == 'type' and isinstance(v, str):
                if v == 'any':
                    continue
                out[k] = TYPE_MAP.get(v, 'string')
            else:
                out[k] = fix_schema(v)
        return out
    if isinstance(s, list):
        return [fix_schema(x) for x in s]
    return s


def to_tools(functions):
    names = {}
    tools = []
    for f in functions:
        safe = re.sub(r'[^a-zA-Z0-9_-]', '_', f['name'])
        names[safe] = f['name']
        tools.append({'type': 'function', 'function': {'name': safe, 'description': f.get('description', ''), 'parameters': fix_schema(f['parameters'])}})
    return tools, names


def norm_str(s):
    # BFCL's string standardisation: case and most punctuation/whitespace are ignored.
    return re.sub(r"[ ,./\-_*^]", '', s.lower()).replace("'", '"')


def value_ok(got, allowed):
    for a in allowed:
        if a == '':
            continue
        if same(got, a):
            return True
    return False


def same(got, want):
    if isinstance(want, bool) or isinstance(got, bool):
        return got == want
    if isinstance(want, (int, float)) and isinstance(got, (int, float)):
        return abs(got - want) < 1e-9
    if isinstance(want, str) and isinstance(got, str):
        return norm_str(got) == norm_str(want)
    if isinstance(want, list) and isinstance(got, list):
        return len(got) == len(want) and all(same(g, w) for g, w in zip(got, want))
    if isinstance(want, dict) and isinstance(got, dict):
        # nested possible-answer dicts hold lists of allowed values per key
        for k, allowed in want.items():
            allowed = allowed if isinstance(allowed, list) else [allowed]
            if k not in got:
                if '' not in allowed:
                    return False
            elif not value_ok(got[k], allowed):
                return False
        return all(k in want for k in got)
    if isinstance(want, (int, float)) and isinstance(got, str):
        try:
            return abs(float(got) - want) < 1e-9
        except ValueError:
            return False
    return False


def call_ok(call, gt):
    (gname, gparams), = gt.items()
    if call['name'] != gname:
        return False
    args = call['args']
    for k, allowed in gparams.items():
        if k not in args:
            if '' not in allowed:
                return False
        elif not value_ok(args[k], allowed):
            return False
    return all(k in gparams for k in args)


def match_all(calls, gts):
    if len(calls) != len(gts):
        return False
    if not gts:
        return True
    first = gts[0]
    for i, c in enumerate(calls):
        if call_ok(c, first) and match_all(calls[:i] + calls[i + 1:], gts[1:]):
            return True
    return False


def bfcl_items():
    items = []
    for cat in ['simple', 'multiple', 'parallel', 'parallel_multiple', 'irrelevance']:
        qs = load_jsonl(os.path.join(DATA, f'bfcl_{cat}.json'))
        ans = {} if cat == 'irrelevance' else {a['id']: a['ground_truth'] for a in load_jsonl(os.path.join(DATA, f'bfcl_ans_{cat}.json'))}
        for q in random.Random(0).sample(qs, N['bfcl_' + cat]):
            items.append(('bfcl_' + cat, q['id'], q, ans.get(q['id'])))
    return items


def run_bfcl(item):
    cat, iid, q, gt = item
    tools, names = to_tools(q['function'])
    r = chat(q['question'][0], tools=tools, max_tokens=1024)
    if 'error' in r:
        return {'ok': False, 'error': r['error'], 'seconds': r['seconds']}
    calls = []
    bad_json = False
    for tc in r['tool_calls']:
        try:
            args = json.loads(tc['function']['arguments'] or '{}')
        except json.JSONDecodeError:
            bad_json = True
            args = {}
        calls.append({'name': names.get(tc['function']['name'], tc['function']['name']), 'args': args})
    ok = (not calls) if cat == 'bfcl_irrelevance' else (not bad_json and match_all(calls, gt))
    return {'ok': ok, 'calls': calls, 'content': r['content'][:300], 'bad_json': bad_json, 'seconds': r['seconds'], 'timings': r['timings']}


# ---------- multiple choice ----------

LETTERS = 'ABCDEFGHIJ'


def mc_prompt(question, options):
    opts = '\n'.join(f'{LETTERS[i]}. {o}' for i, o in enumerate(options))
    return f'{question}\n\n{opts}\n\nReply with only the letter of the correct option.'


def parse_letter(text, n):
    """The answer letter, also when the model explained first (it was asked not to)."""
    text = text.strip()
    rng = LETTERS[:n]
    m = re.fullmatch(r'[(*\s]*([%s])[).*:\s]*' % rng, text)
    if m:
        return m.group(1)
    for pat in (r'answer\s*(?:is|:)?\s*[:*(\s]*([%s])\b' % rng, r'\*\*\(?([%s])\)?[.):]?\*\*' % rng, r'\\boxed\{\(?([%s])\)?\}' % rng):
        found = re.findall(pat, text, re.I)
        if found:
            return found[-1].upper()
    lines = [l for l in text.splitlines() if l.strip()]
    m = re.findall(r'\b([%s])\b' % rng, lines[-1]) if lines else []
    return m[-1] if m else None


def format_ok(text, n):
    return re.fullmatch(r'[(*\s]*[%s][).*\s]*' % LETTERS[:n], text.strip()) is not None


def mmlupro_items():
    rows = pq.read_table(os.path.join(DATA, 'mmlupro.parquet')).to_pylist()
    by = {}
    for r in rows:
        by.setdefault(r['category'], []).append(r)
    items = []
    for cat in sorted(by):
        for r in random.Random(0).sample(by[cat], N['mmlupro_per_cat']):
            items.append(('mmlupro', str(r['question_id']), r, cat))
    return items


def run_mc(question, options, answer):
    # A GBNF grammar allows exactly one option letter, so every model answers directly
    # (no chain of thought for the models that ignore "letter only"): same mode for all.
    grammar = 'root ::= [%s]' % LETTERS[:len(options)]
    r = chat([{'role': 'user', 'content': mc_prompt(question, options)}], max_tokens=2, grammar=grammar)
    if 'error' in r:
        return {'ok': False, 'error': r['error'], 'seconds': r['seconds']}
    got = parse_letter(r['content'], len(options))
    return {'ok': got == answer, 'got': got, 'want': answer, 'content': r['content'][:20], 'seconds': r['seconds']}


def run_mmlupro(item):
    _, _, r, cat = item
    out = run_mc(r['question'], r['options'], LETTERS[r['answer_index']])
    out['category'] = cat
    return out


def thai_items():
    items = []
    for f in ['onet', 'tgat', 'a_level']:
        for i, r in enumerate(load_jsonl(os.path.join(DATA, f'thai_{f}.jsonl'))):
            items.append(('thai', f'{f}_{i}', r, f))
    return items


def run_thai(item):
    _, _, r, exam = item
    keys = [k for k in 'abcde' if r.get(k) not in (None, '')]
    options = [str(r[k]) for k in keys]
    want = LETTERS[keys.index(r['answer'])] if r['answer'] in keys else None
    out = run_mc(r['question'], options, want)
    out['exam'] = exam
    return out


# ---------- GSM8K ----------

def gsm8k_items():
    rows = pq.read_table(os.path.join(DATA, 'gsm8k.parquet')).to_pylist()
    return [('gsm8k', str(i), rows[i], None) for i in sorted(random.Random(0).sample(range(len(rows)), N['gsm8k']))]


def last_number(text):
    nums = re.findall(r'-?\d[\d,]*\.?\d*', text.replace('$', ''))
    if not nums:
        return None
    try:
        return float(nums[-1].replace(',', '').rstrip('.'))
    except ValueError:
        return None


def run_gsm8k(item):
    _, _, r, _ = item
    want = float(r['answer'].split('####')[-1].strip().replace(',', ''))
    prompt = r['question'] + '\n\nSolve step by step, then give the final answer on the last line as "#### <number>".'
    res = chat([{'role': 'user', 'content': prompt}], max_tokens=1536)
    if 'error' in res:
        return {'ok': False, 'error': res['error'], 'seconds': res['seconds']}
    text = res['content']
    tail = text.split('####')[-1] if '####' in text else text
    got = last_number(tail)
    return {'ok': got is not None and abs(got - want) < 1e-6, 'got': got, 'want': want, 'finish': res['finish'],
            'tokens': res['usage'].get('completion_tokens'), 'seconds': res['seconds'], 'timings': res['timings']}


# ---------- HumanEval (generated code runs in a subprocess with a timeout) ----------

def humaneval_items():
    rows = pq.read_table(os.path.join(DATA, 'humaneval.parquet')).to_pylist()
    return [('humaneval', r['task_id'], r, None) for r in sorted(random.Random(0).sample(rows, N['humaneval']), key=lambda r: int(r['task_id'].split('/')[1]))]


def run_humaneval(item):
    _, _, r, _ = item
    prompt = ('Complete the following Python function. Reply with the complete function (including the signature and any imports) '
              'in a single ```python code block.\n\n```python\n' + r['prompt'] + '```')
    res = chat([{'role': 'user', 'content': prompt}], max_tokens=1536)
    if 'error' in res:
        return {'ok': False, 'error': res['error'], 'seconds': res['seconds']}
    blocks = re.findall(r'```(?:python)?\n(.*?)```', res['content'], re.S)
    code = max(blocks, key=len) if blocks else res['content']
    if f"def {r['entry_point']}" not in code:
        code = r['prompt'] + code
    header = '\n'.join(l for l in r['prompt'].splitlines() if l.startswith(('import ', 'from ')))
    program = f"{header}\n{code}\n\n{r['test']}\n\ncheck({r['entry_point']})\n"
    with tempfile.NamedTemporaryFile('w', suffix='.py', delete=False, encoding='utf-8') as f:
        f.write(program)
    try:
        p = subprocess.run([sys.executable, f.name], capture_output=True, timeout=15, cwd=tempfile.gettempdir())
        ok = p.returncode == 0
        err = p.stderr.decode(errors='replace')[-200:]
    except subprocess.TimeoutExpired:
        ok, err = False, 'timeout'
    finally:
        os.unlink(f.name)
    return {'ok': ok, 'err': err if not ok else '', 'tokens': res['usage'].get('completion_tokens'), 'seconds': res['seconds'], 'timings': res['timings']}


# ---------- thinking on: hard maths, to see accuracy and how long it thinks ----------

def think_items():
    rows = [r for r in pq.read_table(os.path.join(DATA, 'mmlupro.parquet')).to_pylist() if r['category'] == 'math']
    return [('think', str(r['question_id']), r, None) for r in random.Random(1).sample(rows, N['think'])]


def run_think(item):
    _, _, r, _ = item
    res = chat([{'role': 'user', 'content': mc_prompt(r['question'], r['options'])}], max_tokens=12000, thinking=True)
    if 'error' in res:
        return {'ok': False, 'error': res['error'], 'seconds': res['seconds']}
    got = parse_letter(res['content'], len(r['options']))
    return {'ok': got == LETTERS[r['answer_index']], 'got': got, 'want': LETTERS[r['answer_index']], 'finish': res['finish'],
            'tokens': res['usage'].get('completion_tokens'), 'seconds': res['seconds'], 'timings': res['timings']}


# ---------- multiple choice, thinking on, free format ----------
# The one-letter grammar cannot measure a model that always thinks: Flint answered "I" (its usual
# first word) whatever the question. This suite is how the models are really used in an agent.

def mc_think_items():
    return [('mc_think', 'mmlu_' + i[1], i[2], 'mmlupro') for i in mmlupro_items()[::5]] + \
           [('mc_think', 'thai_' + i[1], i[2], 'thai') for i in thai_items()[::11]]


def run_mc_think(item):
    _, _, r, kind = item
    if kind == 'mmlupro':
        question, options, want = r['question'], r['options'], LETTERS[r['answer_index']]
    else:
        keys = [k for k in 'abcde' if r.get(k) not in (None, '')]
        question, options = r['question'], [str(r[k]) for k in keys]
        want = LETTERS[keys.index(r['answer'])] if r['answer'] in keys else None
    res = chat([{'role': 'user', 'content': mc_prompt(question, options)}], max_tokens=8192, thinking=True)
    if 'error' in res:
        return {'ok': False, 'error': res['error'], 'seconds': res['seconds'], 'kind': kind}
    got = parse_letter(res['content'], len(options))
    return {'ok': got == want, 'got': got, 'want': want, 'kind': kind, 'finish': res['finish'], 'content': res['content'][-120:],
            'tokens': res['usage'].get('completion_tokens'), 'seconds': res['seconds'], 'timings': res['timings']}


SUITES = {'mc_think': (mc_think_items, run_mc_think), 'bfcl': (bfcl_items, run_bfcl), 'mmlupro': (mmlupro_items, run_mmlupro), 'thai': (thai_items, run_thai),
          'gsm8k': (gsm8k_items, run_gsm8k), 'humaneval': (humaneval_items, run_humaneval), 'think': (think_items, run_think)}


def main():
    label = sys.argv[1]
    suites = sys.argv[2:] or list(SUITES)
    os.makedirs(os.path.join(HERE, 'results'), exist_ok=True)
    out_path = os.path.join(HERE, 'results', f'{label}.jsonl')
    done = set()
    if os.path.exists(out_path):
        for line in open(out_path, encoding='utf-8'):
            d = json.loads(line)
            done.add((d['suite'], d['id']))
    with open(out_path, 'a', encoding='utf-8') as out:
        for s in suites:
            make, run = SUITES[s]
            items = make()
            ok = n = 0
            t0 = time.time()
            for item in items:
                if (item[0], item[1]) in done:
                    continue
                res = run(item)
                res.update({'suite': item[0], 'id': item[1]})
                out.write(json.dumps(res, ensure_ascii=False) + '\n')
                out.flush()
                n += 1
                ok += bool(res['ok'])
            print(f'{label} {s}: {ok}/{n} new items ok ({time.time() - t0:.0f}s)', flush=True)


if __name__ == '__main__':
    main()
