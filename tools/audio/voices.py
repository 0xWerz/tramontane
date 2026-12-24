"""Casting and takes, with VoxCPM2 on this Mac. Nobody real is imitated: each voice is made up from a description, then kept.
usage: act.py cast            several voices for each part, saying the same few sentences -> cast/<who>-<n>.wav
       act.py takes <a> <b> <r> [takes]   every line, directed, in the chosen voices       -> takes/<line>-<n>.wav"""
import sys, os, time, numpy as np, mlx.core as mx, soundfile as sf; from mlx_audio.tts.utils import load
WHO = {
 'a': ("A young woman in her early twenties, soft British accent, low quiet voice with a little breath and grain in it, sitting close, talking to her brother in a car at night, natural and unguarded, not performing",
       "I used to think I could hear it coming, you know? Before the lights. I'd lie there and count, and it was always further away than I thought."),
 'b': ("A man of about thirty, soft British accent, low tired voice, slow and plain, sitting close, talking quietly while he drives at night, holding something back, natural, not performing",
       "I don't really talk about it. There's nothing to say. He went out, and the road was closed, and in the morning there was just the wind."),
 'r': ("An older British man reading the coastal weather warning on the radio at night, calm, formal, even, unhurried",
       "Warnings of gales in all coastal areas. The wind northerly, severe gale nine, increasing storm ten later.") }
SAY = {  # line: who, what, how
 'radio0': ('r', "The coast road is closed, from the pass to the light. I repeat. The coast road is closed.", "calm, formal, even, unhurried"),
 'a1': ('a', "Did you hear that?", "quiet, suddenly alert, listening"),
 'b1': ('b', "They close it every time it blows.", "flat, dismissive, eyes on the road"),
 'a2': ('a', "He drove it anyway.", "quiet, almost to herself, a little bitter"),
 'a3': ('a', "You even brake like him.", "soft, half a smile"),
 'b2': ('b', "You were four.", "dry, gentle, closing the subject"),
 'a4': ('a', "I remember the sound.", "very quiet, far away in thought"),
 'a5': ('a', "That night... what did he say?", "careful, hesitant, finally asking"),
 'b3': ('b', "That he'd be home... before the wind dropped.", "slow, low, heavy, trying to keep his voice steady"),
 'a6': ('a', "Wait. Stop the car.", "urgent, frightened, under her breath"),
 'a7': ('a', "Go back.", "low, insistent, shaken"),
 'a8': ('a', "That's our car.", "barely a whisper, disbelief"),
 'b4': ('b', "We're in our car.", "quiet, refusing to believe it, uneasy"),
 'a9': ('a', "Two four. Seven zero.", "slowly reading a number plate aloud, voice shaking slightly"),
 'a10': ('a', "The wind's dropped.", "whispered, cold dread") }
mx.set_cache_limit(64 << 20); LEFT = int(os.environ.get('BATCH', 6)); t0 = time.time(); m = load('models/VoxCPM2-8bit'); print('loaded', round(time.time() - t0), 's', flush=True)
def speak(path, text, seed, **k):
    global LEFT
    if os.path.exists(path): return sf.info(path).duration
    if LEFT <= 0: print('more to do'); sys.exit(3)
    LEFT -= 1
    mx.random.seed(seed); r = next(m.generate(text=text, inference_timesteps=k.pop('steps', 16), max_tokens=200, **k)); a = np.array(r.audio, dtype='f4').reshape(-1); sf.write(path, a, 48000); mx.clear_cache(); return len(a) / 48000
if sys.argv[1] == 'cast':
    os.makedirs('cast', exist_ok=True)
    for w, (d, text) in WHO.items():
        for n in range(3 if w == 'r' else 6): print(w, n, round(speak(f'cast/{w}-{n}.wav', text, 100 + n, instruct=d), 1), 's of speech', round(time.time() - t0), flush=True)
else:
    os.makedirs('takes', exist_ok=True); ref = dict(zip('abr', sys.argv[2:5])); N = int(sys.argv[5]) if len(sys.argv) > 5 else 6; only = sys.argv[6].split(',') if len(sys.argv) > 6 else list(SAY)
    for k in only:
        w, text, how = SAY[k]; print(k, [round(speak(f'takes/{k}-{n}.wav', text, 500 + n * 7, instruct=how, ref_audio=f'cast/{w}-{ref[w]}.wav'), 1) for n in range(N)], round(time.time() - t0), flush=True)
