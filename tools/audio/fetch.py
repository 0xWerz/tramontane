"""Downloads Freesound previews (the openly playable copy of each recording) into art/source/audio3 and notes author and licence in sources.json. Anything not CC0 or CC BY is refused.
usage: python3 tools/audio/fetch.py id=name ..."""
import re, html, sys, subprocess, json, os
from concurrent.futures import ThreadPoolExecutor
D = "art/source/audio3/"; J = D + "sources.json"; src = json.load(open(J)) if os.path.exists(J) else {}; UA = ["-A", "Mozilla/5.0 asset-fetch/1.0"]; todo = []
for a in sys.argv[1:]:
    i, name = a.split("=")
    if name in src and os.path.exists(D + name + ".ogg"): continue
    s = subprocess.run(["curl", "-sL", *UA, f"https://freesound.org/s/{i}/"], capture_output=True, text=True).stdout
    lic = re.search(r'creativecommons\.org/(licenses/([a-z\-]+)/[\d.]+|publicdomain/zero/[\d.]+)', s); pv = re.search(r'https://cdn\.freesound\.org/previews/\d+/\d+_\d+-[hl]q\.ogg', s); t = re.search(r'<title>(.*?)</title>', s, re.S)
    if not lic or not pv: print("SKIP", i, name, "no licence or preview"); continue
    kind = "CC0" if "zero" in lic.group(1) else "CC " + lic.group(2).upper() + " " + lic.group(1).split("/")[-1]
    if kind != "CC0" and not kind.startswith("CC BY "): print("SKIP", i, name, kind); continue
    title = html.unescape(t.group(1)).replace("Freesound - ", "").strip(); m = re.match(r'(.*) by (\S+)$', title)
    src[name] = {"id": int(i), "title": m.group(1) if m else title, "by": m.group(2) if m else "?", "licence": kind, "url": f"https://freesound.org/s/{i}/"}; print(name, kind, title[:80])
    if not os.path.exists(D + name + ".ogg"): todo.append((name, pv.group(0).replace("-lq", "-hq")))
json.dump(src, open(J, "w"), indent=1)
def get(q): r = subprocess.run(["curl", "-sL", *UA, "-o", D + q[0] + ".ogg", "-w", "%{http_code} %{size_download}", q[1]], capture_output=True, text=True).stdout; return q[0], r
with ThreadPoolExecutor(8) as ex:
    for n, r in ex.map(get, todo): print("  got", n, r)
