"""Set -ub and --spec-draft-n-max on a TRIAL profile (llamaDir _b13468 only). Usage: set_trial.py <profile> <ub> <n_max>"""
import json, os, re, sys
name, ub, n = sys.argv[1:4]
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'config.json')
c = json.load(open(p, encoding='utf-8')); x = c['profiles'][name]
assert x.get('llamaDir', '').endswith('_b13468') and x['host'] == '127.0.0.1', 'not a trial profile'
a = re.sub(r' -ub \d+', '', x['extraArgs'])
a, k = re.subn(r'--spec-draft-n-max \d+', f'--spec-draft-n-max {n}', a); assert k == 1
x['extraArgs'] = a if ub == '512' else a + f' -ub {ub}'
t = p + '.tmp'
with open(t, 'w', encoding='utf-8', newline='\n') as f: f.write(json.dumps(c, indent=2, ensure_ascii=False) + '\n')
os.replace(t, p)
