"""Cuts the chosen takes and works out, from the sound, which shape the lips have when, and where each piece on the screen ends. usage: lips3.py <folder for the cut takes> <lips.json> <cuts.json>"""
import sys, os, json, re, numpy as np, librosa, soundfile as sf, torch, torchaudio; from torchaudio.functional import forced_align, merge_tokens; from lines import SAY
src = open(os.path.dirname(os.path.abspath(__file__)) + '/lips.py').read(); TO = eval(re.search(r'^TO = (.*)$', src, re.M)[1]); TO.update({'CH': ('CH', .75), 'JH': ('CH', .7), 'SH': ('CH', .8), 'ZH': ('CH', .7), 'OY': ('O', .8)}); torch.set_grad_enabled(False); torch.set_num_threads(4); out, dest, dcut = sys.argv[1:4]; os.makedirs(out, exist_ok=True); picks = json.load(open('picks3.json')); picks['t2'] = picks['t1']; SAY['t2'] = SAY['t1'] # said again, into the recorder
D = {}
for l in open('cmudict.dict'):
    w, *p = l.split('#')[0].split()
    if '(' not in w: D[w] = [re.sub(r'\d', '', q) for q in p]
D.update({'tyres': 'T AY R Z'.split(), 'remy': 'R EH M IY'.split(), 'lou': 'L UW'.split(), 'tramontane': 'T R AE M AH N T EY N'.split()}); norm = lambda s: re.sub(r"[^a-z' ]", ' ', s.lower().replace('’', "'").replace('-', ' ')).split()
game = open(os.path.dirname(os.path.abspath(__file__)) + '/../tramontane/src/game/lines.ts').read()
def shown(k): m = re.search(r"\b" + k + r": (\[[^\]]*\]|'[^']*')", game); return re.findall(r"'([^']*)'", m[1]) if m else []
B = torchaudio.pipelines.WAV2VEC2_ASR_BASE_960H; M = B.get_model(dl_kwargs=dict(model_dir='models/align')); L = {c: i for i, c in enumerate(B.get_labels())}; res, cuts = json.load(open(dest)), {}; low = []
for k, n in picks.items():
    y, sr = sf.read(f'takes3/{n}.wav', dtype='float32'); y = y if y.ndim == 1 else y.mean(1); iv = librosa.effects.split(y, top_db=38); a, b = max(0, iv[0][0] - int(.05 * sr)), min(len(y), iv[-1][1] + int(.14 * sr)); y = y[a:b].copy(); f = int(.012 * sr); y[:f] *= np.linspace(0, 1, f); f = int(.05 * sr); y[-f:] *= np.linspace(1, 0, f); sf.write(f'{out}/{k}.wav', y, sr); dur = len(y) / sr
    ws = norm(SAY[k][0]); D.update({w: D[w[:-2]] + ['S' if D[w[:-2]][-1] in ('P', 'T', 'K', 'F', 'TH') else 'Z'] for w in ws if w not in D and w.endswith("'s") and w[:-2] in D}); miss = [w for w in ws if w not in D]
    if miss: print(k, 'not in the dictionary', miss); sys.exit(1)
    x = torch.from_numpy(librosa.resample(y, orig_sr=sr, target_sr=16000))[None]; e = torch.log_softmax(M(x)[0], -1); al, sc = forced_align(e, torch.tensor([[L[c] for c in '|'.join(w.upper() for w in ws)]]), blank=0); sp = merge_tokens(al[0], sc[0].exp()); sec = x.shape[1] / 16000 / e.shape[1]; i = 0; spans = []
    for w in ws: s = sp[i:i + len(w)]; spans.append((s[0].start * sec, s[-1].end * sec)); i += len(w) + 1
    conf = float(np.mean([s.score for s in sp])); low += [(round(conf, 2), k)]; P = shown(k)
    if len(P) > 1:
        c, i = [], 0
        for p in P[:-1]: i += len(norm(p)); c.append(round((spans[i - 1][1] + spans[i][0]) / 2, 2))
        cuts[k] = c + [round(dur, 2)]
    if k == 't1': # on the old tape one word is gone
        q = ws.index('except'); s, e1 = int((spans[q][0] - .03) * sr), int((spans[q + 1][0] - .02) * sr); y[s:e1] = 0; f = int(.02 * sr); y[s - f:s] *= np.linspace(1, 0, f); y[e1:e1 + f] *= np.linspace(0, 1, f); sf.write(f'{out}/{k}.wav', y, sr)
    if k[0] not in 'ab' and k != 't2': res[k] = [[0, 'PP', 0], [round(dur, 3), 'PP', 0]]; json.dump(spans, open(f'{out}/{k}.json', 'w')); continue
    tr = []; last = 0
    for q, (w, (s, e1)) in enumerate(zip(ws, spans)):
        e1 = max(e1, min(e1 + .12, spans[q + 1][0] if q + 1 < len(spans) else dur)); ph = D[w]; g = np.array([1.7 if p[0] in 'AEIOU' else 1. for p in ph]); c = np.concatenate([[0], np.cumsum(g)]) / g.sum()
        if not tr or s - last > .22: tr += ([[round(last + .10, 3), 'PP', 0]] if tr else []) + [[round(max(0, s - .09), 3), TO.get(ph[0], ('kk', .5))[0], 0]]
        for j, p in enumerate(ph): tr.append([round(s + (e1 - s) * (c[j] + c[j + 1]) / 2, 3), *TO.get(p, ('kk', .5))])
        last = e1
    tr.append([round(min(dur, last + .13), 3), 'PP', 0]); res[k] = tr
json.dump(res, open(dest, 'w'), separators=(',', ':')); json.dump(cuts, open(dcut, 'w'), separators=(',', ':')); print(len(res), 'lines with lips; least sure', sorted(low)[:10]); print('cuts', cuts)
