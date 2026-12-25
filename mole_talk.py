#!/usr/bin/env python3
"""Level 0 cases for films: one question to five players.  mole_talk.py N   makes N cases, lets the players talk (sonnet, every place and name checked by code) -> mole_films/NNN.json"""
import json, os, sys
from concurrent.futures import ThreadPoolExecutor
import lobby as L, mole as M
D = f'{L.R}/mole_films'
def make(n):
    p = f'{D}/{n:03d}.json'
    if os.path.exists(p): return json.load(open(p))['events'][0].get('say') is not None or L.talk(p, 'sonnet')
    x = M.one(0, n, 5); E = []; at = {q: v for q, t, k, v in x['statements'] if k == 'at'}; w = {q: v for q, t, k, v in x['statements'] if k == 'with'}; al = {q for q, t, k, v in x['statements'] if k == 'alone'}
    for q in x['order']:
        a = f'at the {at[q]}' if q in at else 'does not remember the place'; b = f'saw {w[q]} there' if q in w else 'nobody else was there' if q in al else 'says nothing about others'
        E.append(dict(i=len(E), who=q, kind='statement', meaning=f'asked where he or she was when the lantern went out: was {a}; {b}. Says it in his or her own funny manner, in one or two short sentences, as a clear statement' if q in at else f'asked where he or she was when the lantern went out: does not remember the place, but {b}. As a clear statement', must=[*([at[q]] if q in at else []), *([w[q].lower()] if q in w else [])]))
    json.dump(dict(id=f'{n:03d}', players={q: dict(manner=L.CREW[q][0], voice=L.CREW[q][1]) for q in x['players']}, events=E, case=x), open(p, 'w'), indent=1, ensure_ascii=False); return L.talk(p, 'sonnet')
if __name__ == '__main__':
    with ThreadPoolExecutor(4) as t: r = list(t.map(make, range(int(sys.argv[1])))); print(sum(map(bool, r)), 'of', len(r))
