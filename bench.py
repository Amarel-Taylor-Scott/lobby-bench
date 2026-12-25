#!/usr/bin/env python3
"""Asks models about the lobbies and counts.   bench.py run --brains haiku,sonnet,opus [--mode single|session]   |   bench.py table
single:  one lobby, ten questions.   session: four earlier rounds of the evening come first, the questions are about the last round only (what is old must not be mixed in)
Every answer is compared with the truth of the program that made the lobby, no model judges.  Ranges: 95 percent (Wilson)."""
import argparse, collections, json, math, os, re, sys, time
from concurrent.futures import ThreadPoolExecutor
import lobby as L
R = os.path.dirname(os.path.abspath(__file__)); HARD = '--hard' in sys.argv; SET, OUT = ('hard', 'results_hard') if HARD else ('lobbies', 'results'); NUM = {str(i): w for i, w in enumerate(L.DIG)}
def load(): return [json.load(open(f'{R}/{SET}/{f}')) for f in sorted(os.listdir(f'{R}/{SET}')) if f.endswith('.json')]
def script(x): return '\n'.join(('*** ' + e['say'] + ' ***') if e['who'] == 'GAME' else f'{e["who"]}: {e["say"]}' for e in x['events'])
def prompt(x, before=()):
    old = ''.join(f'--- round {i + 1} of the evening, already over ---\n{script(b)}\n\n' for i, b in enumerate(before))
    return f'''You are the note-taking assistant of a voice lobby in the video game Lantern Raid. Below is what was said{" during the evening, round after round. Answer ONLY about the last round" if before else ""}. The players joke, change their minds and are sometimes wrong. Lines with *** come from the game itself and are always right.

{old}{"--- the last round, about to start ---" + chr(10) if before else ""}{script(x)}

What is true at the moment the round starts?
{chr(10).join(f'{q["id"]}: {q["ask"]}' for q in x["questions"])}

Answer with one JSON object, the ids as fields, short answers: {{{", ".join(f'"{q["id"]}": "..."' for q in x["questions"])}}}'''
def norm(a):
    a = str(a).lower().strip().strip('."\' '); a = ' '.join(NUM.get(w, w) for w in re.findall(r'[a-z]+|\d', a)) if re.search(r'\d', a) and len(re.findall(r'\d', a)) > 1 else a; return {'five': '5', 'four': '4', 'no one': 'nobody', 'none': 'nobody', 'the ': ''}.get(a, re.sub(r'^the ', '', a))
def right(said, q):
    """an answer counts when it names the right choice and no other one: "Mill first" is right for "mill", "three, four, seven, nine" for the code"""
    t = str(said).lower(); t = re.sub(r'\b(no one|no-one|none|noone)\b', 'nobody', t); a = str(q['answer']).lower(); C = q.get('choices')
    if C == 'names': return set(re.findall(r'[a-z]+', t)) & {n.lower() for n in [*L.CREW, 'nobody']} == set(a.split())
    if not C: return [NUM.get(w, w) for w in re.findall(r'[a-z]+|\d', t) if NUM.get(w, w) in L.DIG][:len(a.split())] == a.split()
    if all(str(c).isdigit() for c in C): m = re.search(r'\d+', t); n = m[0] if m else next((str(L.DIG.index(w)) for w in re.findall(r'[a-z]+', t) if w in L.DIG), ''); return n == a
    hit = {str(c).lower() for c in C if re.search(rf'\b{re.escape(str(c).lower())}\b', t)}; return hit == {a}
def run(brains, mode):
    X = [x for x in load() if x['events'][0].get('say')]; J = [(b, i) for b in brains for i in range(len(X)) if not os.path.exists(f'{R}/{OUT}/{b}.{mode}.{X[i]["id"]}.json')]
    def one(j):
        b, i = j; x = X[i]; bf = [X[(i + k) % len(X)] for k in (5, 9, 13, 17)] if mode == 'session' else (); t = time.time()
        for k in range(3):
            try: a = L.ask(b, prompt(x, bf)); break
            except Exception as e: a = None; time.sleep(8 * (k + 1))
        if a is None: return print(b, x['id'], 'no answer', flush=True)
        r = {q['id']: dict(right=right(a.get(q['id'], ''), q), said=str(a.get(q['id'], ''))[:60], truth=q['answer']) for q in x['questions']}; json.dump(dict(brain=b, mode=mode, lobby=x['id'], seconds=round(time.time() - t, 1), answers=r), open(f'{R}/{OUT}/{b}.{mode}.{x["id"]}.json', 'w'), indent=1); print(b, mode, x['id'], sum(v['right'] for v in r.values()), 'of', len(r), flush=True)
    with ThreadPoolExecutor(5) as p: list(p.map(one, J))
def wilson(k, n):
    if not n: return 0, 0, 0
    p, z = k / n, 1.96; c = (p + z * z / 2 / n) / (1 + z * z / n); h = z * math.sqrt(p * (1 - p) / n + z * z / 4 / n / n) / (1 + z * z / n); return round(100 * p), round(100 * (c - h)), round(100 * (c + h))
def table():
    C = collections.defaultdict(lambda: collections.defaultdict(list)); X = {x['id']: x for x in load()}; W = []
    for f in sorted(os.listdir(f'{R}/{OUT}')):
        if f.endswith('.json') and f.count('.') == 3:
            d = json.load(open(f'{R}/{OUT}/{f}'))
            Q0 = {q['id']: q for q in X[d['lobby']]['questions']}
            for q, v in d['answers'].items(): v['right'] = right(v['said'], Q0[q]); C[(d['brain'], d['mode'])][q].append(v['right']); v['right'] or W.append((d['brain'], d['mode'], d['lobby'], q, v['said'], v['truth']))
    for x in X.values():
        t = __import__('hard').trick(x) if HARD else L.trick(x)
        for q in x['questions']: C[('trick program', 'single')][q['id']].append(right(t[q['id']], q))
    Q = [q['id'] for q in next(iter(X.values()))['questions']]; o = ['| Who | Mode | right | range | ' + ' | '.join(Q) + ' |', '|---' * (len(Q) + 4) + '|']
    for (b, m), D in sorted(C.items(), key=lambda q: -sum(map(sum, q[1].values())) / max(1, sum(map(len, q[1].values())))): k = sum(map(sum, D.values())); n = sum(map(len, D.values())); p, lo, hi = wilson(k, n); o.append(f'| {b} | {m} | {p}% of {n} | {lo} to {hi} | ' + ' | '.join(f'{sum(D[q])}/{len(D[q])}' for q in Q) + ' |')
    print('\n'.join(o)); open(f'{R}/{OUT}/TABLE.md', 'w').write('\n'.join(o) + '\n'); print('\nwrong answers:', len(W)); [print(' ', *w) for w in W[:28]]
if __name__ == '__main__':
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument('cmd', choices=['run', 'table']); a.add_argument('--brains', default='haiku,sonnet,opus'); a.add_argument('--mode', default='single'); a.add_argument('--hard', action='store_true'); o = a.parse_args(); run(o.brains.split(','), o.mode) if o.cmd == 'run' else table()
