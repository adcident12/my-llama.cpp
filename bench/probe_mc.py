"""Flint: multiple choice with an empty think block forced by grammar (A) vs free thinking (B)."""
import collections
import bench
items = bench.mmlupro_items()[::12]
a = b = 0
ga = collections.Counter()
for it in items:
    r = it[2]; opts = r['options']; want = bench.LETTERS[r['answer_index']]
    rng = bench.LETTERS[:len(opts)]
    A = bench.chat([{'role': 'user', 'content': bench.mc_prompt(r['question'], opts)}], max_tokens=12, grammar=f'root ::= "<think></think>" [{rng}]')
    gotA = bench.parse_letter(A.get('content', ''), len(opts)) if 'error' not in A else A['error'][:120]
    B = bench.chat([{'role': 'user', 'content': bench.mc_prompt(r['question'], opts)}], max_tokens=8192)
    gotB = bench.parse_letter(B['content'], len(opts))
    a += gotA == want; b += gotB == want; ga[gotA] += 1
    print(it[3][:9], 'want', want, '| A', repr(A.get('content', '')[:14]), gotA, '| B', gotB, B['finish'], 'reason', len(B['reasoning']), 'chars', round(B['seconds']), 's', flush=True)
print('A', a, 'B', b, 'of', len(items), ga.most_common(6))
