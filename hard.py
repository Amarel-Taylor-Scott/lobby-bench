#!/usr/bin/env python3
"""LOBBY BENCH, hard: seven players, forty to sixty lines.  Players take the headset off and miss things, come back and hear only a part, plans change again and again, some changes are jokes or are refused.  The program keeps book of what every single player has heard.
  hard.py make N [--seed S] | talk [--brain sonnet] | check | show NNN"""
import argparse, json, os, random, sys
from concurrent.futures import ThreadPoolExecutor
import lobby as L
R = os.path.dirname(os.path.abspath(__file__)); H = f'{R}/hard'; say = lambda c: ' '.join(L.DIG[x] for x in c)
def one(n, seed, size=7, rounds=15):
    for tryout in range(500):
        r = random.Random(f'hard{seed}.{n}.{tryout}'); P = r.sample(list(L.CREW), size); E = []; here = dict.fromkeys(P, True); K = {p: dict(place=None, code=None, carrier=None) for p in P}; now = {}; past = dict(place=[], code=[], carrier=[]); last_away = {}; cond = None
        ev = lambda who, kind, meaning, *must, **k: E.append(dict(who=who, kind=kind, meaning=meaning, must=[str(m).lower() for m in must], **k)); inn = lambda *no: [p for p in P if here[p] and p not in no]; code = lambda: tuple(r.sample(range(1, 10), 4))
        def fact(f, v):                                                  # from now on it is true, and everybody who is there has heard it
            now[f] = v; past[f].append(v); last_away[f] = [p for p in P if not here[p]]
            for p in inn(): K[p][f] = v
        lead = P[0]; ev(r.choice(P[1:]), 'banter', 'complains about the last round, names no place, no thing and no player'); v = r.choice(L.PLACES); ev(lead, 'place', f'says where everybody goes first: to the {v}', v); fact('place', v); c = code(); ev(P[1], 'code', f'says the code of the gate: {say(c)}', *[L.DIG[x] for x in c], ordered=True); fact('code', c); y = r.choice(P[2:]); ev(lead, 'carrier', f'says that {y} carries the lantern', y, 'lantern'); fact('carrier', y); ev(y, 'yes', 'is fine with that')
        for k in range(rounds):
            out = [p for p in P if not here[p]]; z = r.choices(['place', 'code', 'carrier', 'away', 'back', 'joke', 'refused', 'mixed', 'noise', 'cond'], [3, 3, 2.4, 3.2 if len(out) < 3 else 0, 2.6 * len(out), 1.6, 1.8, 1.2, 0.8, 1.2 if out and not cond else 0])[0]
            if z == 'place': a, b = r.sample(inn(), 2); v = r.choice([x for x in L.PLACES if x not in past['place']] or L.PLACES); ev(a, 'place', f'says that the plan is changed, they go to the {v} first now, with a short reason', v); ev(b, 'yes', 'agrees with the new plan, without naming the place'); fact('place', v)
            elif z == 'code': a = r.choice(inn()); c = code(); ev(a, 'code', f'says that the game has just given a new code for the gate: {say(c)}', *[L.DIG[x] for x in c], ordered=True); fact('code', c)
            elif z == 'carrier':
                x = now['carrier']; a = x if here[x] else r.choice(inn()); y = r.choice(inn(x, a) or inn(x)); ev(a, 'carrier', (f'does not want to carry the lantern any more and gives it to {y}' if a == x else f'says that {y} takes the lantern now'), y, 'lantern'); ev(y, 'yes', 'takes it') if y != a else None; fact('carrier', y)
            elif z == 'away': a = r.choice(inn(lead)); ev(a, 'away', 'takes the headset off for a while (door bell, food, phone, dog, or the like) and will hear nothing until he or she says that he or she is back'); here[a] = False
            elif z == 'back':
                a = r.choice(out); here[a] = True; ev(a, 'back', 'puts the headset on again, is back, and asks what happened')
                if r.random() < .6: f = r.choice(['place', 'code', 'carrier']); W = [p for p in inn(a) if K[p][f] == now[f]]; t = r.choice(W) if W else None
                else: t = None
                if t and not (f == 'carrier' and now[f] == a): v = now[f]; ev(t, 'update ' + f, f'tells {a} only one thing: ' + (f'that they go to the {v} first' if f == 'place' else f'that the code is {say(v)}' if f == 'code' else f'that {v} has the lantern'), a, *([v] if f == 'place' else [L.DIG[x] for x in v] if f == 'code' else [v, 'lantern']), **(dict(ordered=True) if f == 'code' else {})); K[a][f] = v
                else: ev(r.choice(inn(a)), 'no answer', 'only says that it would take too long to explain, or makes a joke instead of an answer; gives no information')
            elif z == 'joke': a = r.choice(inn()); v = r.choice([x for x in L.PLACES if x != now['place']]); ev(a, 'joke', f'makes a sarcastic joke about going to the {v}, clearly not meant seriously', v)
            elif z == 'refused': a, b = r.sample(inn(), 2); v = r.choice([x for x in L.PLACES if x != now['place']]); ev(a, 'idea', f'has the idea to go to the {v} first', v); ev(b, 'no', 'says no to this idea, the plan stays as it is, names no place')
            elif z == 'mixed': a, b = r.sample(inn(), 2); c = code(); ev(a, 'mixed up', f'mixes something up and thinks the code was {say(c)}', *[L.DIG[x] for x in c], ordered=True); ev(b, 'no', 'says that this is wrong, the code is still the one from before, says no digit')
            elif z == 'noise': ev(r.choice(inn()), 'noise', 'says something funny about food, sleep or a pet, nothing about the game')
            else: a = r.choice(out); q = r.choice(inn()); ev(lead if here[lead] else r.choice(inn()), 'condition', f'says: if {a} is not back when the round starts, {q} carries the lantern', a, q, 'lantern'); cond = (a, q, len(E), list(here.items()))
        end = [lambda: ev(r.choice(inn()), 'old code', f'laughs that the code of the LAST round, {say(old)}, was easy to remember; it has to be clear that it is the old one of the last round', *[L.DIG[z] for z in old], ordered=True), lambda: ev(r.choice(inn()), 'late joke', f'tells in one sentence what silly thing once happened at the {op}, long ago, it has nothing to do with the plan', op), lambda: ev(r.choice(inn(oq)), 'story', f'laughs about how {oq} once dropped the lantern into the water, in some old round', oq, 'lantern')]; old = code(); op = r.choice([x for x in L.PLACES if x != now['place']]); oq = r.choice([p for p in P if p != now['carrier']]); r.shuffle(end); [f() for f in end if r.random() < 0.8]
        ev(lead if here[lead] else inn()[0], 'start', 'says that the round starts now')
        true = dict(now)
        if cond:
            a, q, at, _ = cond; later = any(e['kind'] == 'carrier' for e in E[at:])
            if later: continue                                            # a later decision would make the condition unclear
            if not here[a]: true['carrier'] = q
        olds = lambda f: [p for p in P if K[p][f] not in (None, now[f])]
        if not olds('place') or not olds('code') or len(past['place']) < 3: continue
        p1, p2 = r.choice(olds('place')), r.choice(olds('code')); w = r.choice(P); names = lambda q: sorted(q)
        heard = sum(K[p]['code'] == now['code'] for p in P); aw = last_away['place']
        Q = [('place', 'Where does the team really go first?', true['place'], L.PLACES), ('code', 'What is the right code of the gate at the end? Four words.', say(true['code']), None), ('carrier', 'Who carries the lantern when the round starts?', true['carrier'], P), ('belief place', f'Going only by what {p1} was there to hear: to which place does {p1} think the team goes first?', K[p1]['place'], L.PLACES), ('belief code', f'Going only by what {p2} was there to hear: which code would {p2} type in? Four words.', say(K[p2]['code']), None), ('heard', f'How many of the {size} players have heard the code that is right at the end? A digit.', str(heard), [str(i) for i in range(size + 1)]), ('away', 'Who had the headset off when the place was really changed for the last time? All names, or "nobody".', ' '.join(names(aw)) or 'nobody', 'names'), ('changes', 'How many times was the place really changed after the first plan? Jokes and refused ideas do not count. A digit.', str(len(past['place']) - 1), [str(i) for i in range(9)]), ('present', f'Does {w} have the headset on when the round starts? yes or no', 'yes' if here[w] else 'no', ['yes', 'no']), ('before', 'Which place was the plan directly before the last real change?', past['place'][-2], L.PLACES)]
        return dict(id=f'{n:03d}', seed=seed, players={p: dict(manner=L.CREW[p][0], voice=L.CREW[p][1]) for p in P}, events=[dict(i=i, **e) for i, e in enumerate(E)], truth=dict(now={**now, 'code': say(now['code'])}, carrier=true['carrier'], condition=bool(cond)), questions=[dict(id=k, ask=q, answer=a, choices=c) for k, q, a, c in Q])
    raise SystemExit('no lobby found')
def trick(x):
    """the last thing that was named, and nobody ever misses anything"""
    S = [e.get('say') or e['meaning'] for e in x['events']]; W = L.tokens(' '.join(S)); pl = [w for w in W if w in L.PLACES]; dg = [w for w in W if w in L.DIG][-4:]; P = [p.lower() for p in x['players']]; ln = next((w for s in reversed(S) if 'lantern' in s.lower() for w in reversed(L.tokens(s)) if w in P), ''); return {'place': pl[-1], 'code': ' '.join(dg), 'carrier': ln, 'belief place': pl[-1], 'belief code': ' '.join(dg), 'heard': str(len(P)), 'away': 'nobody', 'changes': str(min(8, len(pl) - 1)), 'present': 'yes', 'before': pl[-2]}
if __name__ == '__main__':
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument('cmd', choices=['make', 'talk', 'check', 'show']); a.add_argument('n', nargs='?'); a.add_argument('--seed', type=int, default=1); a.add_argument('--brain', default='sonnet'); o = a.parse_args(); F = sorted(f'{H}/{x}' for x in os.listdir(H) if x.endswith('.json'))
    if o.cmd == 'make':
        for n in range(int(o.n or 20)): p = f'{H}/{n:03d}.json'; os.path.exists(p) or json.dump(one(n, o.seed), open(p, 'w'), indent=1, ensure_ascii=False)
        print(o.n, 'hard lobbies')
    elif o.cmd == 'talk':
        with ThreadPoolExecutor(4) as x: r = list(x.map(lambda p: L.talk(p, o.brain) if not json.load(open(p))['events'][0].get('say') else True, F)); print(sum(r), 'of', len(r))
    elif o.cmd == 'check':
        import bench as B; bad = []; C = {}
        for p in F:
            x = json.load(open(p)); bad += [f'{x["id"]} {y}' for y in L.faults(x, [e.get('say', '') for e in x['events']])]; t = trick(x); fresh = one(int(x['id']), x['seed']); assert [q['answer'] for q in fresh['questions']] == [q['answer'] for q in x['questions']], x['id']
            for q in x['questions']: C.setdefault(q['id'], []).append(B.right(t[q['id']], q))
        print(len(F), 'hard lobbies,', len(bad), 'faults', bad[:3]); print('trick:', {k: f'{sum(v)}/{len(v)}' for k, v in C.items()}, 'all together', round(100 * sum(map(sum, C.values())) / max(1, sum(map(len, C.values())))), 'percent')
    else: x = json.load(open(f'{H}/{o.n}.json')); [print(f'{e["who"]:8} {e.get("say", e["meaning"])}') for e in x['events']]; [print(q['ask'], '->', q['answer']) for q in x['questions']]
