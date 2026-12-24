"""Chooses the best take of every new line: the words must be right (heard.json), then the most natural one that is neither rushed nor dragged. usage: pick3.py   writes picks3.json, prints what has no clean take"""
import sys, os, json, re, glob, numpy as np, librosa, torch; from lines import SAY
torch.set_num_threads(4); torch.set_grad_enabled(False); R = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, R + '/rater/SpeechMOS-1.2.0'); from speechmos.utmos22.strong.model import UTMOS22Strong
u = UTMOS22Strong(); u.load_state_dict(torch.load(R + '/rater/w.pt', map_location='cpu', weights_only=True)); u.eval()
ONE = 'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split(); TEN = '_ _ twenty thirty forty fifty sixty seventy eighty ninety'.split()
num = lambda n: ONE[n] if n < 20 else (TEN[n // 10] + (' ' + ONE[n % 10] if n % 10 else '') if n < 100 else ' '.join(ONE[int(c)] for c in str(n)))
def words(s): s = re.sub(r'\d+', lambda q: ' ' + num(int(q[0])) + ' ', s.lower().replace('’', "'").replace('-', ' ')); return re.sub(r"[^a-z' ]", ' ', s).replace('tires', 'tyres').replace('grey', 'gray').split()
def wrong(a, b):
    d = np.arange(len(b) + 1)
    for i, x in enumerate(a, 1):
        p = d.copy(); d[0] = i
        for j, y in enumerate(b, 1): d[j] = min(p[j] + 1, d[j - 1] + 1, p[j - 1] + (x != y))
    return int(d[-1])
W = json.load(open('takes3/heard.json')); old = json.load(open('rated3.json')) if os.path.exists('rated3.json') else {}; picks, bad = {}, []
for k, (t, how) in SAY.items():
    want = words(t); c = []
    for f in sorted(glob.glob(f'takes3/{k}-*.wav')):
        n = os.path.basename(f)[:-4]
        if n not in old:
            y, _ = librosa.load(f, sr=16000); iv = librosa.effects.split(y, top_db=38); a, b = (iv[0][0] / 16000, iv[-1][1] / 16000) if len(iv) else (0, 0); old[n] = [float(u(torch.from_numpy(y)[None], 16000)[0]), b - a, float(np.mean(np.abs(y) > .985))]
        s, d, clip = old[n]; e = wrong(want, words(W.get(n, ''))); c.append((e, s, d, clip, n, W.get(n, '')))
    if not c: bad.append((k, 'no takes')); continue
    mid = np.median([q[2] for q in c]); best = min(c, key=lambda q: (q[0], -(q[1] - 1.2 * abs(np.log(max(q[2], .05) / max(mid, .05))) - 50 * q[3]))); picks[k] = best[4]
    if best[0]: bad.append((k, t, best[5], f'{best[1]:.2f}'))
json.dump(old, open('rated3.json', 'w')); json.dump(picks, open('picks3.json', 'w'), indent=0); s = [old[n][0] for n in picks.values()]; print(len(picks), 'chosen, natural', round(float(np.mean(s)), 2), 'worst', sorted((round(old[n][0], 2), n) for n in picks.values())[:8])
for b in bad: print('NOT CLEAN', *b, sep=' | ')
