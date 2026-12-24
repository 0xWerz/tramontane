"""Cuts single strokes out of a real recording of windscreen wipers, and puts a real radio dial through a small loudspeaker. usage: uv run --with numpy python tools/audio/wipers.py <scratch folder>"""
import subprocess,sys,numpy as np; W=sys.argv[1]
def rd(f,ch=1): return np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f,'-ac',str(ch),'-ar','44100','-f','f32le','-'],capture_output=True).stdout,'<f4').reshape(-1,ch).copy()
def wr(a,f,q): subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar','44100','-ac',str(a.shape[1]),'-i','-','-codec:a','libmp3lame','-b:a',q,f],input=a.astype('<f4').tobytes(),check=True)
S='art/source/audio5/'; O='public/assets/snd/'; a=rd(S+'wiper1.ogg')[:,0]; e=np.sqrt(np.convolve(a*a,np.ones(441)/441,'same')); on=[]; i=0; th=np.percentile(e,97)
while i<len(e):
    if e[i]>th: on.append(i); i+=int(1.2*44100)
    else: i+=1
print('loud strokes at',[round(x/44100,2) for x in on])
def cut(s,l,fi=.012,fo=.10):
    w=a[int(s*44100):int((s+l)*44100)].copy(); n=len(w); f=int(fi*44100); g=int(fo*44100); w[:f]*=np.linspace(0,1,f)**2; w[-g:]*=np.linspace(1,0,g)**2; return w[:,None]
k=on[3]/44100; loud=[cut(on[j]/44100-.10,.74) for j in (2,4)]; soft=[cut(on[j]/44100+.70,.80) for j in (2,4)]; m=max(abs(x).max() for x in loud)
for n,w in zip(('wipe0','wipe1','wipe2','wipe3'),(loud[0],loud[1],soft[0],soft[1])): w=w/m*.85; wr(w,O+n+'.mp3','96k'); print(n,'peak %.2f'%abs(w).max(),'rms %.3f'%np.sqrt((w*w).mean()))
# the radio: a real dial being turned, with a real short-wave hiss under it, through a small car loudspeaker (180 Hz to 3.8 kHz)
t=rd(S+'tuning.mp3')[:,0]; h=rd(S+'shortwave.mp3')[:,0]; n=int(14*44100); r=np.zeros(n); t=t[int(.2*44100):][:n]; r[:len(t)]+=t/abs(t).max()*.8; r+=np.resize(h/np.sqrt((h*h).mean())*.03,n); wr(r[:,None],W+'/radio0.mp3','128k')
subprocess.run(['ffmpeg','-v','error','-y','-i',W+'/radio0.mp3','-af','highpass=f=220,highpass=f=180,lowpass=f=3600,lowpass=f=4200,acompressor=threshold=-24dB:ratio=5:attack=4:release=120,afade=t=in:d=0.4,afade=t=out:st=12.6:d=1.4,loudnorm=I=-20:TP=-3','-ac','1','-ar','32000','-b:a','72k',O+'radio.mp3'],check=True)
