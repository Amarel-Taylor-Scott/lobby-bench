#!/usr/bin/env python3
"""THREE INTERVIEWS: where do they contradict each other, or themselves?   A program invents the case, so it knows every contradiction, and also the traps: rounded times, other words for the same thing, and people who say that they are not sure.
Nothing here says who lies, and nervousness is not looked at: a contradiction is a place where two sentences cannot both be true.
  statements.py make N | talk | run --brains haiku,sonnet,opus | table | page   (page: results as one HTML file)"""
import argparse, collections, html, json, os, random, re, sys, time
from concurrent.futures import ThreadPoolExecutor
import lobby as L
from bench import wilson
R = L.R; D, OUT = f'{R}/statements', f'{R}/results_statements'
# fact: what is asked, sentences, possible values: (word that must appear, words that mean the same and are allowed as another way to say it)
FACT = dict(
 time=('when the store room was opened', [('ten past eight', 'shortly after eight'), ('half past nine', 'about nine thirty'), ('quarter to eleven', 'not quite eleven')]),
 opener=('who opened the store room', [('Marta', 'the shift leader Marta'), ('Oskar', 'Oskar from the workshop'), ('Selma', 'Selma from accounting')]),
 key=('where the key was before', [('in the drawer', 'in the desk drawer'), ('on the hook', 'on the hook by the door'), ('in the van', 'in the glove box of the van')]),
 van=('the colour of the van in the yard', [('white', 'a light, whitish'), ('blue', 'a dark blue'), ('red', 'a bright red')]),
 boxes=('how many boxes stood in the store room', [('four', 'four of them'), ('six', 'half a dozen'), ('nine', 'nine of them')]),
 light=('the light in the corridor', [('was on', 'was burning'), ('was off', 'was not burning'), ('flickered', 'was flickering')]),
 door=('which door was used', [('back door', 'door at the back'), ('front door', 'main entrance'), ('side door', 'little door at the side')]),
 phone=('who was on the phone at that time', [('Henrik', 'Henrik, the driver'), ('Paula', 'Paula from the front desk'), ('Bruno', 'old Bruno')]),
 weather=('the weather', [('raining', 'pouring'), ('dry', 'not a drop of rain'), ('snowing', 'snow coming down')]),
 alarm=('the alarm', [('never went off', 'stayed silent'), ('went off once', 'rang one time'), ('went off twice', 'rang two times')]),
 dog=('where the dog was', [('under the desk', 'lying under the desk'), ('outside', 'out in the yard'), ('at the vet', 'at the animal doctor')]),
 lunch=('what they had to eat that evening', [('soup', 'a pot of soup'), ('pizza', 'two pizzas'), ('nothing', 'not a bite')]))
def one(n, seed=1):
    r = random.Random(f'st{seed}.{n}'); F = list(FACT); true = {f: r.randrange(3) for f in F}; W = ['A', 'B', 'C']; k = [0, 2, 3, 1, 4, 2, 3, 0, 4, 1][n % 10]; bad = r.sample(F, k); S = {w: [] for w in W}; real = []
    for f in F:
        who = r.sample(W, r.choice([2, 2, 3])) if f in bad else r.sample(W, r.choice([1, 2, 2, 3])); odd = None
        if f in bad: odd = r.choice(who); other = r.choice([v for v in range(3) if v != true[f]])
        for w in who: S[w].append(dict(fact=f, v=other if w == odd else true[f], way=0 if r.random() < .55 else 1, sure=True))
        if f in bad: real.append(dict(fact=f, kind='between', who=odd))
    ok = [f for f in F if f not in bad]
    if k and r.random() < .6:                                            # somebody contradicts himself, early and late
        f = r.choice([x for x in ok if any(s['fact'] == x for w in W for s in S[w])]); w = r.choice([w for w in W if any(s['fact'] == f for s in S[w])]); S[w].append(dict(fact=f, v=r.choice([v for v in range(3) if v != true[f]]), way=0, sure=True, late=True)); real.append(dict(fact=f, kind='self', who=w)); ok.remove(f)
    for f in r.sample(ok, 2):                                            # not sure: another value, but said as a guess. That is no contradiction
        c = [w for w in W if not any(s['fact'] == f for s in S[w])]
        if c: S[r.choice(c)].append(dict(fact=f, v=r.choice([v for v in range(3) if v != true[f]]), way=0, sure=False))
    E, t = [], 0
    for w in W:
        first = [s for s in S[w] if not s.get('late')]; r.shuffle(first); late = [s for s in S[w] if s.get('late')]
        for i, s in enumerate(first + late): q, V = FACT[s['fact']]; t = 0 if i == 0 else t; E.append(dict(i=len(E), id=f'{w}{i + 1}', who=w, at=20 + i * r.randint(17, 34), kind=s['fact'], meaning=f'{q}: "{V[s["v"]][s["way"]]}"' + ('' if s['sure'] else '. Says clearly that he or she is only guessing and does not remember') + ('. Comes back to it near the end of the talk, without noticing that it was said differently before' if s.get('late') else ''), must=[V[s['v']][s['way']]], not_=[x for v, z in enumerate(V) if v != s['v'] for x in z], v=s['v'], sure=s['sure']))
    return dict(id=f'{n:03d}', events=E, real=real)
def faults(x, T):
    F = []
    if len(T) != len(x['events']): return [f'{len(T)} answers for {len(x["events"])} points']
    for e, s in zip(x['events'], T):
        l = s.lower()
        if e['must'][0].lower() not in l: F.append(f'{e["id"]}: the words "{e["must"][0]}" have to be in it exactly: "{s}"')
        b = [w for w in e['not_'] if w.lower() in l and w.lower() not in e['must'][0].lower()]
        if b: F.append(f'{e["id"]}: may not contain {b}: "{s}"')
        if not 5 <= len(s.split()) <= 45: F.append(f'{e["id"]}: 5 to 45 words')
        if not e['sure'] and not re.search(r"guess|not sure|don't remember|do not remember|can't remember|no idea|could be wrong|couldn't swear|might be wrong|don't quote|can't swear", l): F.append(f'{e["id"]}: has to say clearly that it is only a guess')
    return F
def talk(p):
    x = json.load(open(p))
    if x['events'][0].get('say'): return True
    base = '''Three people (A, B, C) were asked separately about the same evening in a small invented company, after a box had disappeared from the store room. Write what they answer, the way people talk in an interview.
''' + '\n'.join(f'{e["id"]}. {e["meaning"]}' for e in x['events']) + '''

RULES: one answer for each number, 8 to 35 words, spoken language, each person with a manner of his own. The words in quotation marks have to appear exactly like that. Do not mention any other point of the list in an answer, and nothing that would settle or explain a difference. Do not point out that somebody says something different.
Answer: {"answers": ["...", ...]}'''; a = L.ask('sonnet', base)['answers']
    for k in range(5):
        F = faults(x, a)
        if not F: break
        a = L.ask('sonnet', base + '\n\nYOUR LAST VERSION:\n' + json.dumps(a, ensure_ascii=False) + '\n\nREPAIR THESE AND GIVE BACK ALL:\n- ' + '\n- '.join(F))['answers']
    if faults(x, a): print(x['id'], 'not clean', faults(x, a)[:2]); return False
    for e, s in zip(x['events'], a): e['say'] = s.strip()
    json.dump(x, open(p, 'w'), indent=1, ensure_ascii=False); print(x['id'], 'talks', flush=True); return True
clock = lambda s: f'{s // 60:02d}:{s % 60:02d}'
def script(x): return '\n\n'.join(f'INTERVIEW {w}\n' + '\n'.join(f'{e["id"]} [{clock(e["at"])}] {e["say"]}' for e in x['events'] if e['who'] == w) for w in 'ABC')
def prompt(x): return f'''Three people were asked separately about the same evening. Find every place where two statements cannot both be true: between two people, or within one interview.

{script(x)}

Not a contradiction: a rounded time, other words for the same thing, a point that only one person mentions, or a statement in which somebody says that he is only guessing.
There may be none. Give for every contradiction one pair of statements. Answer with one JSON object: {{"contradictions": [{{"a": "A3", "b": "B7", "about": "..."}}]}}'''
UNCLEAR = {'lunch'}      # "we had soup" and "I did not eat" can both be true: found on 2026-12-24 when the models did not count it. The fault was in the test, so it does not count for or against
def score(x, a):
    E = {e['id']: e for e in x['events']}; hit, false = set(), 0; real = {q['fact'] for q in x['real']} - UNCLEAR
    for c in a:
        p, q = E.get(str(c.get('a', '')).strip()), E.get(str(c.get('b', '')).strip())
        if p and q and p['kind'] == q['kind'] and p['kind'] in UNCLEAR: continue
        if p and q and p['kind'] == q['kind'] and p['v'] != q['v'] and p['sure'] and q['sure'] and p['kind'] in real: hit.add(p['kind'])
        else: false += 1
    return dict(real=len(real), found=len(hit), false=false)
def cases(): return [json.load(open(f'{D}/{f}')) for f in sorted(os.listdir(D)) if f.endswith('.json')]
def run(brains):
    J = [(b, x) for x in cases() if x['events'][0].get('say') for b in brains if not os.path.exists(f'{OUT}/{b}.{x["id"]}.json')]
    def f(j):
        b, x = j
        for k in range(3):
            try: a = L.ask(b, prompt(x))['contradictions']; break
            except Exception as e: a = None; time.sleep(8)
        if a is None: return
        s = score(x, a); json.dump(dict(brain=b, case=x['id'], **s, said=a), open(f'{OUT}/{b}.{x["id"]}.json', 'w'), indent=1); print(b, x['id'], s, flush=True)
    with ThreadPoolExecutor(5) as p: list(p.map(f, J))
def table():
    C = collections.defaultdict(lambda: [0, 0, 0, 0])
    X = {x['id']: x for x in cases()}
    for f in os.listdir(OUT): d = json.load(open(f'{OUT}/{f}')); d.update(score(X[d['case']], d['said'])); c = C[d['brain']]; c[0] += d['real']; c[1] += d['found']; c[2] += d['false']; c[3] += 1
    o = ['| Model | contradictions found | range | false alarms | interviews |', '|---|---|---|---|---|'] + ['| {} | {} of {} | {} to {}% | {} | {} x 3 |'.format(b, c[1], c[0], *wilson(c[1], c[0])[1:], c[2], c[3]) for b, c in sorted(C.items(), key=lambda q: (-q[1][1], q[1][2]))]; print('\n'.join(o)); open(f'{R}/TABLE_STATEMENTS.md', 'w').write('\n'.join(o) + '\n')
if __name__ == '__main__':
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument('cmd', choices=['make', 'talk', 'run', 'table', 'show']); a.add_argument('n', nargs='?'); a.add_argument('--brains', default='haiku,sonnet,opus'); o = a.parse_args()
    if o.cmd == 'make':
        for n in range(int(o.n or 20)): p = f'{D}/{n:03d}.json'; os.path.exists(p) or json.dump(one(n), open(p, 'w'), indent=1, ensure_ascii=False)
        X = cases(); print(len(X), 'cases,', sum(len(x['real']) for x in X), 'contradictions,', sum(1 for x in X for e in x['events'] if not e['sure']), 'guesses as traps')
    elif o.cmd == 'talk':
        with ThreadPoolExecutor(4) as t: r = list(t.map(talk, [f'{D}/{x["id"]}.json' for x in cases()])); print(sum(r), 'of', len(r))
    elif o.cmd == 'run': run(o.brains.split(','))
    elif o.cmd == 'table': table()
    else: x = json.load(open(f'{D}/{o.n}.json')); print(script(x)); print(x['real'])
