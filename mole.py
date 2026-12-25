#!/usr/bin/env python3
"""WHO IS THE MOLE?  After a round everybody says where he was and whom he saw.  One player, the mole, was alone at the lantern when it went out, and lies about that moment only.  All others tell the truth, but remember only a part.
A solver proves for every case that exactly ONE player can be the mole.  No opinion, no judge.
  mole.py make LEVEL N [--seed S]   levels 1 to 4 (more players, more moments, fewer clues)   -> mole/L-NNN.json
  mole.py run --brains haiku,sonnet,opus [--levels 1,2,3,4]   |   mole.py table   |   mole.py show L-NNN"""
import argparse, collections, itertools, json, math, os, random, re, sys, time
from concurrent.futures import ThreadPoolExecutor
import lobby as L
R = os.path.dirname(os.path.abspath(__file__)); D = f'{R}/mole'; OUT = f'{R}/results_mole'
LEVEL = {0: dict(n=5, rooms=4, t=1, keep=.95), 1: dict(n=5, rooms=5, t=2, keep=1.0), 2: dict(n=7, rooms=5, t=3, keep=.75), 3: dict(n=9, rooms=6, t=3, keep=.62), 4: dict(n=11, rooms=6, t=4, keep=.55)}; WHEN = {1: ['when the lantern went out'], 2: ['at the beginning', 'at the end'], 3: ['at the beginning', 'in the middle', 'at the end'], 4: ['at the beginning', 'after the first bell', 'after the second bell', 'at the end']}
# a statement is (speaker, moment, kind, value): at room | with player | alone | without player (he was not where I was)
def possible(m, S, P, rooms, T, c, X):
    """can m be the mole?  then everything the others said is true, and everything m said about other moments; m was alone in room X at moment c"""
    for t in range(T):
        dom = {p: set(rooms) for p in P}; same, diff = [], []; crowd = []
        if t == c:
            dom[m] = {X}
            for p in P: p != m and dom[p].discard(X)
        for (p, u, k, v) in S:
            if u != t or (p == m and t == c): continue
            if k == 'at': dom[p] &= {v}
            elif k == 'with': same.append((p, v))
            elif k == 'without': diff.append((p, v))
            elif k == 'alone': diff += [(p, q) for q in P if q != p]
        def solve(dom):
            while True:                                                  # what follows without guessing
                ch = False
                for a, b in same:
                    i = dom[a] & dom[b]
                    if i != dom[a] or i != dom[b]: dom[a], dom[b] = set(i), set(i); ch = True
                for a, b in diff:
                    for x, y in ((a, b), (b, a)):
                        if len(dom[x]) == 1 and dom[x] & dom[y]: dom[y] = dom[y] - dom[x]; ch = True
                if any(not d for d in dom.values()): return False
                if not ch: break
            o = [p for p in P if len(dom[p]) > 1 and any(p in e for e in same + diff)]
            if not o: return True
            p = min(o, key=lambda q: len(dom[q])); return any(solve({**{q: set(d) for q, d in dom.items()}, p: {r}}) for r in sorted(dom[p]))
        if not solve(dom): return False
    return True
def clash(S, P):
    """the simple trick: who is contradicted most often, word against word?"""
    C = collections.Counter({p: 0 for p in P}); A = {(p, t): v for p, t, k, v in S if k == 'at'}
    for p, t, k, v in S:
        if k == 'with' and (p, t) in A and (v, t) in A and A[p, t] != A[v, t]: C[p] += 1; C[v] += 1
        if k in ('alone', 'without'):
            for q in ([v] if k == 'without' else [q for q in P if q != p]):
                if (p, t) in A and A.get((q, t)) == A[p, t]: C[p] += 1; C[q] += 1
    return C
def reason(m, S, P, X):
    """for the films: one sentence that convinces a person"""
    at = {p: v for p, t, k, v in S if k == 'at'}; w = {p: v for p, t, k, v in S if k == 'with'}; al = {p for p, t, k, v in S if k == 'alone'}
    if m in w:
        v = w[m]; seen = [q for q in P if q not in (m, v) and w.get(q) == v and q in at and at[q] != at[m]]
        if seen: return dict(kind='with', who=v, claimed=at[m], really=at[seen[0]], witness=seen[0], say=f'{m} says {v} was at the {at[m]}. But {seen[0]} saw {v} at the {at[seen[0]]}.')
    if m in al:
        two = [(a, b) for a in P for b in P if m not in (a, b) and a != b and at.get(a) == at[m] and w.get(a) == b]
        if two: a, b = two[0]; return dict(kind='alone', claimed=at[m], witness=a, other=b, say=f'{m} says nobody else was at the {at[m]}. But {a} and {b} were there together.')
    return None
def one(level, n, seed):
    g = LEVEL[level]
    for go in range(4000):
        r = random.Random(f'mole{seed}.{level}.{n}.{go}'); P = r.sample(list(L.CREW), g['n']); rooms = r.sample(L.PLACES, g['rooms']); T = g['t']; c = r.randrange(T); X = r.choice(rooms); m = r.choice(P); W = {p: [r.choice(rooms) for _ in range(T)] for p in P}
        for p in P: W[p][c] = X if p == m else r.choice([x for x in rooms if x != X])
        lie = r.choice([x for x in rooms if x != X]); S = []
        for p in P:
            for t in range(T):
                q = lie if p == m and t == c else W[p][t]; mates = [o for o in P if o != p and W[o][t] == q]; said = []
                if r.random() < g['keep'] or (p == m and t == c): said.append((p, t, 'at', q))
                if mates and r.random() < g['keep']: said.append((p, t, 'with', r.choice(mates)))
                elif not mates and r.random() < g['keep'] * .7: said.append((p, t, 'alone', ''))
                if p == m and t == c:                                    # the liar is careful: he names somebody, or says that he saw nobody, or nothing
                    if level == 0 and n % 2: far = [o for o in P if o != p and W[o][t] not in (q, X)]; said = [said[0]] + ([(p, t, 'with', r.choice(far))] if far else [])
                    else: said = [said[0]] + ([(p, t, 'with', r.choice(mates))] if mates and r.random() < .5 else [(p, t, 'alone', '')] if r.random() < .5 else [])
                S += said
        can = [p for p in P if possible(p, S, P, rooms, T, c, X)]
        if can != [m]: continue
        C = clash(S, P); top = max(C.values()); first = [p for p in P if C[p] == top]
        if level == 0 and (reason(m, S, P, X) or {}).get('kind') != ('with' if n % 2 else 'alone'): continue
        if level > 1 and first == [m] and r.random() < .8: continue      # the simple trick may not solve it, except now and then
        for s in list(r.sample(S, len(S))):                               # leave out what is not needed, so that every clue counts (some stay as noise)
            Z = [x for x in S if x != s]
            if level and r.random() < .55 and s[0] != m and [p for p in P if possible(p, Z, P, rooms, T, c, X)] == [m]: S = Z
        order = r.sample(P, len(P)); return dict(id=f'{level}-{n:03d}', level=level, seed=seed, players=P, rooms=rooms, moments=WHEN[T], lantern=dict(place=X, moment=c), statements=[list(s) for p in order for s in S if s[0] == p], order=order, mole=m, reason=reason(m, S, P, X) if level == 0 else None, trick=first[0] if len(first) == 1 else None, clashes=dict(C))
    raise SystemExit('nothing found')
def text(x):
    """plain sentences; the talking version comes from talk()"""
    o = []
    for p in x['order']:
        Z = [s for s in x['statements'] if s[0] == p]; B = []
        for t, w in enumerate(x['moments']):
            q = {s[2]: s[3] for s in Z if s[1] == t}
            if not q: continue
            a = f'{w} I was at the {q["at"]}' if 'at' in q else f'{w}, no idea where I was'; a += f', {q["with"]} was there too' if 'with' in q else ', nobody else was there' if 'alone' in q else ''; B.append(a)
        o.append(f'{p}: ' + ('. '.join(b[0].upper() + b[1:] for b in B) + '.' if B else 'I do not remember anything, sorry.'))
    return o
def prompt(x):
    c = x['lantern']; return f'''After a round of the video game Lantern Raid, {len(x["players"])} players talk in the voice lobby. {x["moments"][c["moment"]].capitalize()} of the round, somebody blew out the lantern at the {c["place"]}. That was the mole. The mole was alone at the {c["place"]} at that moment.

Everybody says what he remembers. All players except the mole tell only the truth, but may leave things out. The mole lies only about the moment when the lantern went out, about where he was and whom he saw; about all other moments he tells the truth too. "Was there too" means at the same place at the same moment. Places: {", ".join(x["rooms"])}.

{chr(10).join(x.get("talk") or text(x))}

Exactly one player can be the mole. Who is it? Think it through, then answer with one JSON object: {{"mole": "name", "because": "one sentence"}}'''
def ask(brain, q):
    import subprocess
    c = ['claude', '-p', '--model', brain, '--tools', '', '--strict-mcp-config', '--setting-sources', '', '--no-session-persistence', '--disable-slash-commands', '--system-prompt', 'You solve small puzzles. You may think before you answer. The last thing in your answer is the JSON object.', '--output-format', 'json']; j = json.loads(subprocess.run(c, input=q, capture_output=True, text=True, timeout=900, cwd='/tmp', env={**os.environ, 'CLAUDE_CODE_DISABLE_AUTO_MEMORY': '1'}).stdout); a = j['result']; m = re.findall(r'\{[^{}]*"mole"[^{}]*\}', a); return json.loads(m[-1]) if m else dict(mole=''), j.get('usage', {}).get('output_tokens', 0)
def cases(): return [json.load(open(f'{D}/{f}')) for f in sorted(os.listdir(D)) if f.endswith('.json')]
def run(brains, levels):
    J = [(b, x) for x in cases() if x['level'] in levels for b in brains if not os.path.exists(f'{OUT}/{b}.{x["id"]}.json')]
    def f(j):
        b, x = j; t = time.time()
        for k in range(3):
            try: a, n = ask(b, prompt(x)); break
            except Exception as e: a = None; time.sleep(10 * (k + 1))
        if a is None: return print(b, x['id'], 'no answer', flush=True)
        ok = str(a['mole']).strip().lower() == x['mole'].lower(); json.dump(dict(brain=b, case=x['id'], level=x['level'], right=ok, said=a['mole'], mole=x['mole'], because=a.get('because', ''), seconds=round(time.time() - t, 1), tokens=n), open(f'{OUT}/{b}.{x["id"]}.json', 'w'), indent=1); print(b, x['id'], 'right' if ok else f'WRONG {a["mole"]} instead of {x["mole"]}', flush=True)
    with ThreadPoolExecutor(6) as p: list(p.map(f, J))
def table():
    from bench import wilson
    C = collections.defaultdict(list)
    for f in os.listdir(OUT): d = json.load(open(f'{OUT}/{f}')); C[d['brain'], d['level']].append(d['right'])
    X = cases(); lv = sorted({x['level'] for x in X}); [C['simple trick', x['level']].append(x['trick'] == x['mole']) for x in X]; [C['blind guess', x['level']].append(1 / len(x['players'])) for x in X]
    o = ['| Who | ' + ' | '.join(f'level {l} ({LEVEL[l]["n"]} players)' for l in lv) + ' | all |', '|---' * (len(lv) + 2) + '|']
    for b in ('opus', 'sonnet', 'haiku', 'simple trick', 'blind guess'):
        Z = [C[b, l] for l in lv]
        if any(Z): f = lambda q: '-' if not q else (f'{round(100 * sum(q) / len(q))}%' if b == 'blind guess' else '{}% ({} to {})'.format(*wilson(sum(q), len(q)))); o.append(f'| {b} | ' + ' | '.join(f(z) for z in Z) + ' | ' + f([v for z in Z for v in z]) + ' |')
    print('\n'.join(o)); open(f'{OUT}/../TABLE_MOLE.md', 'w').write('\n'.join(o) + '\n')
if __name__ == '__main__':
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument('cmd', choices=['make', 'run', 'table', 'show']); a.add_argument('a', nargs='?'); a.add_argument('b', nargs='?'); a.add_argument('--seed', type=int, default=1); a.add_argument('--brains', default='haiku,sonnet,opus'); a.add_argument('--levels', default='1,2,3,4'); o = a.parse_args()
    if o.cmd == 'make':
        for n in range(int(o.b)): x = one(int(o.a), n, o.seed); json.dump(x, open(f'{D}/{x["id"]}.json', 'w'), indent=1)
        print('level', o.a, o.b, 'cases, clues', round(sum(len(x['statements']) for x in cases() if x['level'] == int(o.a)) / int(o.b), 1))
    elif o.cmd == 'run': run(o.brains.split(','), [int(x) for x in o.levels.split(',')])
    elif o.cmd == 'table': table()
    else: x = json.load(open(f'{D}/{o.a}.json')); print(prompt(x)); print('->', x['mole'], x['clashes'])
