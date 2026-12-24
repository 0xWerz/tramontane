"""The same lines by the second engine, Ming 3.0: once in the two made-up voices, once in its own two British ones. -> takes2/<set>-<line>.wav"""
import sys, os, time, numpy as np, mlx.core as mx, soundfile as sf; from mlx_audio.tts.utils import load_model; from mlx_audio.tts.models.bailingmm.bailingmm import ming3_instruction
from importlib import util; os.makedirs('takes2', exist_ok=True)
TEXT = {'a': "I used to think I could hear it coming, you know? Before the lights. I'd lie there and count. And it was always further away than I thought.", 'b': "I don't really talk about it. There's nothing to say. He went out, and the road was closed, and in the morning, there was just the wind."}
SAY = dict(a1=("Did you hear that?", '惊讶'), b1=("They close it every time it blows.", '中性'), a2=("[Breathing] He drove it anyway.", '悲伤'), a3=("You even brake like him.", '中性'), b2=("[Sigh] You were four.", '悲伤'), a4=("I remember the sound.", '悲伤'), a5=("[Breathing] That night. What did he say?", '悲伤'), b3=("That he'd be home, before the wind dropped.", '悲伤'), a6=("Wait. Stop the car.", '恐惧'), a7=("Go back.", '恐惧'), a8=("That's our car.", '恐惧'), b4=("We're in our car.", '恐惧'), a9=("Two four. Seven zero.", '恐惧'), a10=("The wind's dropped.", '恐惧'))
mx.set_cache_limit(64 << 20); left = int(os.environ.get('BATCH', 14)); t0 = time.time(); m = load_model('models/Ming-3.0-tts-0.5B-bf16'); print('loaded', round(time.time() - t0), flush=True)
for kind in ('same', 'own'):
    for k, (text, feel) in SAY.items():
        f = f'takes2/{kind}-{k}.wav'
        if os.path.exists(f): continue
        if left <= 0: print('more to do'); sys.exit(3)
        left -= 1; w = k[0]; mx.random.seed(7); kw = dict(ref_audio=f"cast/{dict(a='a-0', b='b-2')[w]}.wav", ref_text=TEXT[w], instruct=ming3_instruction(emotion=feel)) if kind == 'same' else dict(voice=dict(a='UK_Charlotte', b='UK_George')[w])
        try: r = next(m.generate(text=text, max_tokens=300, **kw)); a = np.array(r.audio, dtype='f4').reshape(-1); sf.write(f, a, r.sample_rate); print(kind, k, round(len(a) / r.sample_rate, 1), round(time.time() - t0), flush=True)
        except Exception as e: print('FAILED', kind, k, str(e)[:160], flush=True)
        mx.clear_cache()
