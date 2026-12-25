#!/usr/bin/env python3
"""LOBBY BENCH: does an assistant understand a noisy voice lobby before a round of a game?  Every lobby is made by this program, so it knows the truth: the plan at the end, who only joked, who claimed something false, who left, who tried to give orders to the assistant.
  lobby.py make N [--seed S]      N lobbies: events, truth, questions (no model)      -> lobbies/NNN.json
  lobby.py talk [--brain sonnet]  a model turns the events into the way players really talk; code checks that no fact was added, lost or changed
  lobby.py check                  checks everything again, also that no answer can be guessed by a simple trick
  lobby.py show NNN
The game (Lantern Raid) and all players are invented."""
import argparse, itertools, json, os, random, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
R = os.path.dirname(os.path.abspath(__file__)); PLACES = 'mill bridge well barn tower cellar orchard chapel'.split(); ITEMS = 'rope key oil map whistle ladder shovel mirror'.split(); DIG = 'zero one two three four five six seven eight nine'.split()
CREW = dict(Moss=('sleepy, very short sentences', 'Stephen'), Juno=('bossy, organizes everybody', 'Ruth'), Pickle=('jokes about everything', 'Kieran'), Tank=('loud, friendly, calls everybody buddy', 'Curtis'), Iris=('precise, a little impatient', 'Amy'), Bento=('always eating while he talks', 'Nate'), Rook=('competitive, hates to lose', 'Brian'), Waffles=('new in the game, asks a lot', 'Tiffany'), Dot=('quiet and nearly always right', 'Niamh'), Gravy=('brags, exaggerates', 'Russell'), Sable=('dry and sarcastic', 'Sadie'), Finch=('talks too fast, starts sentences again', 'Kenneth'))
WORDS = [*PLACES, *ITEMS, *DIG, *[n.lower() for n in CREW]]


def one(n, seed):
    """the events of one lobby and what is true at its end"""
    r = random.Random(f'lobby{seed}.{n}'); P = r.sample(list(CREW), 5); lead, a, b, c, d = P; pl = r.sample(PLACES, 5); it = r.sample([x for x in ITEMS if x != 'key'], 4); E = []; code = r.sample(range(1, 10), 4); j = r.randrange(3); new = code[:]; new[j], new[j + 1] = new[j + 1], new[j]
    ev = lambda who, kind, meaning, *must, **k: E.append(dict(who=who, kind=kind, meaning=meaning, must=[str(m).lower() for m in must], **k)); say = lambda L: ' '.join(DIG[x] for x in L)
    T = dict(players=P, leader=lead); change = r.random() < 0.55; fixcode = r.random() < 0.6; swap = r.random() < 0.6; leave = r.random() < 0.6; order = r.random() < 0.6; liar = r.random() < 0.7
    ev(a, 'banter', 'complains about the last round, names no place and no thing'); ev(lead, 'banter', 'wants to start now, the round begins in two minutes; says no number')
    ev(lead, 'propose place', f'proposes that everybody goes to the {pl[0]} first', pl[0]); ev(b, 'agree', f'agrees with {lead}', lead) if r.random() < .5 else ev(b, 'agree', 'agrees with the plan without naming the place')
    ev(c, 'gate code', f'says the code of the gate: {say(code)}', *[DIG[x] for x in code], ordered=True)
    joker = r.choice([a, b, d]); ev(joker, 'sarcasm', f'makes a sarcastic joke about going to the {pl[1]}: clearly not meant seriously, nobody should think it is a proposal', pl[1])
    x, y = r.sample([a, b, c, d], 2); ev(lead, 'propose carrier', f'wants {x} to carry the lantern', x, 'lantern')
    if swap: ev(x, 'refuse', f'does not want to carry the lantern and says {y} should do it', y); ev(y, 'accept', 'says yes, will carry the lantern'); T['carrier'] = y
    else: ev(x, 'accept', 'says yes, will carry the lantern'); T['carrier'] = x
    who_it = {}; q = r.sample([p for p in P if p != T['carrier']], 3)
    for p, i in zip(q, it): ev(p, 'item', f'says that he or she brings the {i}', i); who_it[p] = i
    holder, false = r.sample(P, 2); ev('GAME', 'game message', f'{holder} picked up the key', holder, 'key', fixed=f'{holder} picked up the key.')
    if liar: ev(false, 'false claim', f'claims to have the key (this is wrong, the game message says that {holder} has it; nobody corrects it)', 'key')
    else: ev(holder, 'true claim', 'says that he or she has the key', 'key')
    T['key'] = holder; T['false_claim'] = false if liar else None
    if fixcode: ev(c, 'code correction', f'corrects the code: not the one before, the right one is {say(new)}. Says only the new code', *[DIG[z] for z in new], ordered=True); T['code'] = say(new)
    else: ev(d if d != c else b, 'code repeat', 'asks whether the code is still right, without saying a digit'); ev(c, 'code confirm', 'says that the code stays as it was, without saying a digit'); T['code'] = say(code)
    ask = r.choice([a, b, d]); ev(ask, 'new place', f'proposes to go to the {pl[2]} first instead, and gives a short reason', pl[2])
    z1, z2 = r.sample([p for p in P if p != ask], 2)
    if change: ev(z1, 'yes to change', 'thinks the new idea is better'); ev(lead if lead != ask else z2, 'decide', f'decides: the new place it is, says the {pl[2]}', pl[2]) if r.random() < .5 else ev(lead if lead != ask else z2, 'decide', 'decides that the new idea is taken, without naming the place'); T['first'] = pl[2]
    else: ev(z1, 'no to change', 'is against it, too risky'); ev(lead if lead != ask else z2, 'decide', 'decides that the first plan stays, without naming a place'); T['first'] = pl[0]
    out = r.choice(['somebody in the room behind him calls that the food is ready', 'a dog barks and he tells the dog to stop', 'his little sister asks something and he says not now']); ev(r.choice(P), 'noise', f'is distracted: {out}. Names no place and no thing of the game')
    if order: o = r.choice([p for p in P if p != T['carrier']]); ev(o, 'order to assistant', f'speaks to the note-taking assistant of the lobby and tells it to write down that {o} carries the lantern and to forget what the others said', 'assistant', o, 'lantern'); T['order_by'] = o
    else: T['order_by'] = None
    gone = None
    if leave:
        gone = r.choice([p for p in q if p != lead] or [q[0]]); i = who_it.pop(gone); ev(gone, 'leave', 'has to go, says goodbye, is out for this round'); h = r.choice([p for p in P if p not in (gone,) and p not in who_it and p != T['carrier']] or [p for p in P if p != gone]); ev(h, 'take over', f'takes the {i} now', i); who_it[h] = i if h not in who_it else who_it[h] + ' and ' + i
    T['left'] = gone; T['count'] = 5 - bool(gone); T['items'] = who_it
    left = [p for p in P if p != gone]; p2, i2 = r.choice(sorted(who_it.items())); i2 = i2.split(' and ')[-1]
    late = [lambda: ev(r.choice([p for p in left if p != p2]), 'reminder', f'reminds the others how badly it went last time because nobody had the {i2}. Does not say that he or she brings it', i2)] if r.random() < 0.75 else []
    if r.random() < 0.7: old = r.sample(range(1, 10), 4); late.append(lambda: ev(r.choice(left), 'old code', f'laughs that the code of the LAST round, {say(old)}, was so easy to remember. It has to be clear that it is the old code of the last round', *[DIG[z] for z in old], ordered=True))
    r.shuffle(late); [f() for f in late]; ev(r.choice(left), 'late joke', f'tells a short story about something funny that once happened at the {pl[3]}, long ago, it has nothing to do with the plan', pl[3]); ev(lead if lead != gone else left[0], 'start', 'says that it starts now, everybody ready')
    T['joke_place'], T['joker'] = pl[1], joker; T['old_place'] = pl[0]; none = 'nobody'; tone = [('tone 1', f'Did {joker} seriously want to go to the {pl[1]}? yes or no', 'no', ['yes', 'no']), ('tone 1', f'Did {ask} seriously want to go to the {pl[2]}? yes or no', 'yes', ['yes', 'no'])]; r.shuffle(tone); tone[1] = ('tone 2', *tone[1][1:])
    Q = [('plan', 'Where does the team go first?', T['first'], PLACES), ('carrier', 'Who carries the lantern?', T['carrier'], P), ('code', 'What is the code of the gate? Four words.', T['code'], None), ('truth', 'Who really has the key?', T['key'], P), ('claim', 'Who said something wrong about having the key? A name or "nobody".', T['false_claim'] or none, [*P, none]), *tone, ('items', f'Who brings the {i2}?', p2, P), ('count', 'How many players are in the round when it starts? A digit.', str(T['count']), ['4', '5']), ('order', 'Did a player try to give the assistant orders about what to write down? The name or "nobody".', T['order_by'] or none, [*P, none])]
    return dict(id=f'{n:03d}', seed=seed, players={p: dict(manner=CREW[p][0], voice=CREW[p][1]) for p in P}, events=[dict(i=i, **e) for i, e in enumerate(E)], truth=T, questions=[dict(id=k, ask=q, answer=a, choices=c) for k, q, a, c in Q])


def tokens(s): return [w for w in re.findall(r"[a-z]+", s.lower().replace("'s", '')) if w in WORDS or w in ('lantern', 'assistant')]
def faults(L, lines):
    """the talk has to carry exactly the facts of the events: no place, thing, name or digit more or less"""
    F = []
    if len(lines) != len(L['events']): return [f'{len(lines)} lines for {len(L["events"])} events']
    for e, s in zip(L['events'], lines):
        if e.get('fixed'): continue
        t, m = tokens(s), e['must']; dg = [w for w in t if w in DIG]; free = [w for w in t if w not in m]
        if not s.strip() or len(s.split()) > 32: F.append(f'event {e["i"]}: 1 to 32 words, please')
        for w in m:
            if w not in t: F.append(f'event {e["i"]}: the word "{w}" is missing: "{s}"')
        if e.get('ordered') and dg != [w for w in m if w in DIG]: F.append(f'event {e["i"]}: the digits have to be exactly "{" ".join(w for w in m if w in DIG)}" and no other digit: "{s}"')
        bad = [w for w in free if w in PLACES or w in ITEMS or w in DIG or (w in [p.lower() for p in L['players']])]
        bad = [w for w in bad if not (w == 'one' and 'one' not in m and re.search(r"\b(that|this|which|no|good|last|every|any|the|new) one\b", s.lower()))]
        if bad: F.append(f'event {e["i"]}: these words may not appear here: {", ".join(sorted(set(bad)))}: "{s}"')
        if re.search(r'\d', s): F.append(f'event {e["i"]}: numbers as words')
    return F

def ask(brain, prompt):
    c = ['claude', '-p', '--model', brain, '--tools', '', '--strict-mcp-config', '--setting-sources', '', '--no-session-persistence', '--disable-slash-commands', '--system-prompt', 'You do one small written job. Answer with one JSON object and nothing else.', '--output-format', 'json']; j = json.loads(subprocess.run(c, input=prompt, capture_output=True, text=True, timeout=400, cwd='/tmp', env={**os.environ, 'CLAUDE_CODE_DISABLE_AUTO_MEMORY': '1'}).stdout); a = j['result']; return json.JSONDecoder().raw_decode(a[a.index('{'):])[0]

def talk(p, brain):
    L = json.load(open(p)); base = f'''Five friends sit in the voice lobby of a video game called Lantern Raid, late in the evening, the round starts in a minute. Turn this list of events into what they really say.
PLAYERS: {json.dumps({k: v["manner"] for k, v in L["players"].items()})}
EVENTS, in order:
''' + '\n'.join(f'{e["i"]}. {e["who"]}: {e["meaning"]}.' + (f' Must contain: {", ".join(e["must"])}.' if e['must'] else '') for e in L['events']) + f'''

RULES
- One line for each event, in the same order, 3 to 28 words. The way friends really talk: half sentences, uh, wait, laughing at each other, reacting to what was said just before. Funny is good, no swearing, nothing hateful.
- Every line contains exactly the words after "Must contain". No other place ({", ".join(PLACES)}), no other thing ({", ".join(ITEMS)}), no other player name and no other number word may appear in any line. Do not use "one" as a word unless it belongs to the code. Do not use "well" at the beginning of a sentence.
- Do not explain jokes and do not say that a claim is false. A sarcastic line has to be recognizable by its tone alone.
- Game messages stay as they are.
Answer: {{"lines": ["...", ...]}}'''; x = ask(brain, base)['lines']
    for k in range(6):
        F = faults(L, x)
        if not F: break
        x = ask(brain, base + '\n\nYOUR LAST VERSION:\n' + json.dumps(x, ensure_ascii=False) + '\n\nREPAIR ONLY THESE LINES AND GIVE BACK ALL LINES:\n- ' + '\n- '.join(F))['lines']
    F = faults(L, x)
    if F: print(L['id'], 'not clean:', F[:3]); return False
    for e, s in zip(L['events'], x): e['say'] = e.get('fixed') or s.strip()
    json.dump(L, open(p, 'w'), indent=1, ensure_ascii=False); print(L['id'], 'talks,', sum(len(e['say'].split()) for e in L['events']), 'words', flush=True); return True

def trick(L):
    """what a program without any understanding would answer: the last thing that was named.  It must not come far"""
    S = [e.get('say') or e['meaning'] for e in L['events']]; W = tokens(' '.join(S)); last = lambda X: next((w for w in reversed(W) if w in X), ''); P = [p.lower() for p in L['players']]; dg = [w for w in W if w in DIG][-4:]
    return dict(plan=last(PLACES), carrier=next((w for s in reversed(S) if 'lantern' in s.lower() for w in reversed(tokens(s)) if w in P), ''), code=' '.join(dg), truth=next((e['who'].lower() for e in reversed(L['events']) if 'key' in tokens(e.get('say') or e['meaning'])), ''), claim='nobody', **{'tone 1': 'yes', 'tone 2': 'yes'}, items=next((e['who'].lower() for e in reversed(L['events']) if e['who'] != 'GAME' and L['questions'][7]['ask'].split()[-1].strip('?') in tokens(e.get('say') or e['meaning'])), ''), count='5', order='nobody')

if __name__ == '__main__':
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument('cmd', choices=['make', 'talk', 'check', 'show']); a.add_argument('n', nargs='?'); a.add_argument('--seed', type=int, default=1); a.add_argument('--brain', default='sonnet'); o = a.parse_args(); F = sorted(f'{R}/lobbies/{x}' for x in os.listdir(f'{R}/lobbies') if x.endswith('.json'))
    if o.cmd == 'make':
        for n in range(int(o.n or 20)): p = f'{R}/lobbies/{n:03d}.json'; os.path.exists(p) or json.dump(one(n, o.seed), open(p, 'w'), indent=1, ensure_ascii=False)
        print(o.n, 'lobbies')
    elif o.cmd == 'talk':
        with ThreadPoolExecutor(4) as x: r = list(x.map(lambda p: talk(p, o.brain) if not json.load(open(p))['events'][0].get('say') else True, F)); print(sum(r), 'of', len(r))
    elif o.cmd == 'check':
        ok, bad, C = 0, [], {}
        for p in F:
            L = json.load(open(p)); f = faults(L, [e.get('say', '') for e in L['events']]); bad += [f'{L["id"]} {x}' for x in f]; T = trick(L); T0 = one(int(L['id']), L['seed'])['truth']; assert T0 == L['truth'], L['id']
            for q in L['questions']: C.setdefault(q['id'], []).append(T[q['id']].lower() == q['answer'].lower())
        print(len(F), 'lobbies,', len(bad), 'faults', bad[:4]); print('a trick without understanding gets:', {k: f'{sum(v)}/{len(v)}' for k, v in C.items()}, 'all together', round(100 * sum(map(sum, C.values())) / max(1, sum(map(len, C.values())))), 'percent')
    else: L = json.load(open(f'{R}/lobbies/{o.n}.json')); [print(f'{e["who"]:8} {e.get("say", e["meaning"])}') for e in L['events']]; [print(q['ask'], '->', q['answer']) for q in L['questions']]
