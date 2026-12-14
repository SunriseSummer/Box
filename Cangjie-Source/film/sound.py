"""Eight-minute stereo score, narration edit, lower thirds and effects."""
from pathlib import Path
import soundfile as sf, numpy as np, scipy.signal as ss, json, os
from narrate import base,script
from cues import chapters,landings
os.chdir(base); dst=base/'build';dst.mkdir(exist_ok=True)
sr=44100;duration=480; N=sr*duration
pi=np.pi; rng=np.random.default_rng(3129)
def tt(sec):return np.arange(round(sr*sec),dtype='f')/sr
def save(name,a):
    print(name,a.shape,float(abs(a).max()),flush=True)
    sf.write(dst/(name+'.wav'),a,sr,subtype="FLOAT")
def clock(t):
    m=round(t*1000);return f'{m//3600000:02d}:{m//60000%60:02d}:{m//1000%60:02d},{m%1000:03d}'
from narrate import word_by_line, dst as takes
import hashlib
sub=[];voice=np.zeros(N,'f');duck=np.zeros(N//441,'f')
assert len(script())==32
for i,lines in enumerate(script()):
    clip=takes/f'{i:02}.mp3'
    meta=json.loads(clip.with_suffix('.json').read_text())
    assert meta['sha256']==hashlib.sha256(''.join(lines).encode()).hexdigest(),i
    words=meta['words']
    start=words[0]['offset']/1e7
    last=(words[-1]['offset']+words[-1]['duration'])/1e7
    pad=min(.88,(15-(last-start))*.5)-start
    assert pad>0, (clip, pad)
    y,fs=sf.read(clip,dtype='float32')
    y=ss.resample_poly(y,sr,fs)
    y=ss.sosfilt(ss.butter(2,72,fs=sr,btype='high',output='sos'),y)
    y*=.134/np.sqrt(np.mean(y*y))
    y=.91*np.tanh(y/.91)
    keep=int((14.99-pad)*sr)
    assert not np.any(abs(y[keep:])>.001),clip
    y=y[:keep]
    y[:220]*=np.linspace(0,1,220);y[-600:]*=np.linspace(1,0,600)
    a=i*15+pad
    voice[round(a*sr):round(a*sr)+len(y)]+=y
    duck[round((a+start)*100)-13:round((a+last)*100)+16]=1
    cues=word_by_line(lines,words)+[min(last+.43,14.87-pad)]
    for j,line in enumerate(lines):
        sub.append([a+cues[j],a+cues[j+1]-.01,line])
Path('build/sub.json').write_text(json.dumps(sub,ensure_ascii=False,indent=1))
Path('build/zh.srt').write_text(''.join(f'{i+1}\n{clock(a)} --> {clock(b)}\n{l}\n\n' for i,(a,b,l) in enumerate(sub)))
Path('build/chapters.ffmeta').write_text(';FFMETADATA1\ntitle=方寸之间 · 仓颉编程语言 1.0.6\n'+''.join(f'[CHAPTER]\nTIMEBASE=1/1000\nSTART={a*1000}\nEND={b*1000}\ntitle={l}\n' for (a,l),(b,_) in zip(chapters,chapters[1:]+[(480,'')])))
save('narration',voice)
bed=np.zeros((N,2),'f'); fx=np.zeros_like(bed)
def place(bank,a,y,vol,pan):
    k=round(a*sr);m=min(N-k,len(y))
    if m<1:return
    bank[k:k+m,0]+=y[:m]*(vol*np.sqrt(1-pan))
    bank[k:k+m,1]+=y[:m]*(vol*np.sqrt(1+pan))
def tone(midi,dur,kind):
    t=tt(dur); f=440*2**((midi-69)/12); p=2*pi*f*t
    if kind=='glass':
        y=np.sin(p+.54*np.exp(-8*t)*np.sin(2.003*p))+.34*np.sin(2.001*p)*np.exp(-1.7*t)+.20*np.sin(3.012*p)*np.exp(-5*t)+.14*np.sin(4.08*p)*np.exp(-11*t)
        y*=np.exp(-t*2.1)*(1-np.exp(-t*230))
    if kind=='felt':
        y=np.sin(p)+.56*np.sin(2*p+.005)*np.exp(-t*1.8)+.24*np.sin(p*3.003)*np.exp(-t*2)+.07*np.sin(p*5.02)*np.exp(-4*t)
        y*=np.exp(-t*1.6)*(1-np.exp(-t*170))
    if kind=='pad':
        ph=rng.uniform(-pi,pi)
        y=(np.sin(p+ph+.24*np.sin(4*t))+.56*np.sin(p*1.004-ph)+.34*np.sin(p*2.001+ph)+.14*np.sin(p*3.005-ph))*.55
        y*=np.sin(pi*(t/dur)**.87)**1.6
    if kind=='sub':
        y=np.tanh(1.4*np.sin(p)+.39*np.sin(2*p)+.14*np.sin(3*p))
        y*=(1-np.exp(-55*t))*np.exp(-1.2*t)
    y[-1600:]*=np.linspace(1,0,1600)
    return y
def noise(dur,lo,hi):
    return ss.sosfilt(ss.butter(2,[lo,hi],fs=sr,btype='bandpass',output='sos'),rng.normal(size=round(dur*sr))).astype('f')
def kick():
    t=tt(.65)
    return (.86*np.sin(2*pi*(51*t+2.8*(1-np.exp(-t*42))))+.09*noise(.65,700,3000)*np.exp(-t*90))*np.exp(-8*t)
def impact(at):
    t=tt(2.65)
    place(fx,at,np.sin(2*pi*(39*t+7*(1-np.exp(-9*t))))*np.exp(-2.5*t),.22,0)
    place(fx,at,noise(2.65,80,800)*np.exp(-3*t),.18,.16)
def click(at,pan=0,vol=1):
    t=tt(.19)
    for off,f in ((-.032,560),(0,340)):
        place(fx,at+off,(noise(.19,690,5400)*.57+np.sin(2*pi*t*f)*.56+np.sin(2*pi*t*1130)*.19)*np.exp(-t*58),.105*vol,pan)
    u=tt(.24)
    place(fx,at-.26,noise(.24,360,1780)*np.sin(np.pi*u/.24)**2,.056*vol,-pan)
def air(at,vol=1,sec=1.1):
    u=tt(sec)
    for p in [-.76,.76]:
        place(fx,at-.79*sec,noise(sec,240,1500)*(np.sin(pi*(u/sec)**2.4)**4),.115*vol,p)
beat=.625
# D minor / Bb major 9 / F add9 / C suspended, then an ascending bridge.
harm=[(38,53,57,60,65,69),(34,53,57,60,62,65),(41,53,57,60,67,69),(36,52,55,60,62,67),(31,50,53,57,58,65),(33,52,55,57,61,64),(38,50,53,57,60,65),(36,52,55,58,62,67)]
forms=[[0,1,2,3,4,5],[0,2,1,3,0,0],[1,2,0,3,1,2],[4,0,4,1,5,5],[0,1,3,2,4,3],[1,3,2,0,4,5]]
sheets=[0,1,2,4,1,2,4,4,2,0,1,1,0,4,4,2,1,2,5,4,3,3,0,2,3,5,2,4,0,1,4,1]
energy=[.68,.82,.30,.43,.56,.38,.61,.38,.41,.61,.45,.62,.56,.44,.64,.32,.47,.62,.64,.87,.60,.33,.61,.35,.62,1,.38,.53,.81,.51,.88,.41]
for i in range(32):
    now=i*15;E=energy[i]
    for j in range(6):
        bar=now+2.5*j
        if i==31 and j>3:continue
        chord=harm[forms[sheets[i]][j]]
        if i==31 and j==3:chord=harm[6]
        for k,m in enumerate(chord[1:5]):
            place(bed,max(0,bar-.45),tone(m,4.25,'pad'),.032+.016*E,[-.68,.08,.65,-.18][k])
        place(bed,bar,tone(chord[0],2.6,'sub'),.108+.04*E,0)
        arp=[1,3,4,2,5,4,3,2] if i%3 else [2,4,3,5,4,3,1,3]
        for step,member in enumerate(arp):
            t=bar+step*beat/2
            if step%2 and E<.58:continue
            if (i,j)==(25,4) or (i==31 and j==3 and step>0):continue
            if i in (0,1,19,25,30) and step in (0,4):
                place(bed,t,tone(chord[member]+12,2.2,'glass'),.043,(-1)**j*.42)
            place(bed,t,tone(chord[member],1.9,'felt' if i%4<2 else 'glass'),(.052 if step%4==0 else .031)*(.5+E),.6*np.sin(step*2.17+j*.3))
        if E>.42 and not (i==25 and j==4):
            for step in ([0,3,5] if E>.68 else [0,5]):
                place(bed,bar+step*beat/2,kick(),.24*E,0)
            for step in ([2,6] if E>.55 else [6]):
                t=tt(.22);snd=(noise(.22,500,6200)+.24*np.sin(2*pi*t*189))*np.exp(-28*t)
                place(bed,bar+step*beat/2,snd,.086*E,.22)
            for step in [1,3,5,7]:
                t=tt(.12);place(bed,bar+step*beat/2,noise(.12,7200,14400)*np.exp(-65*t),.041*E,(-1)**j*.45)
    if i:air(now,.95 if i in (1,5,10,11,15,17,20,21,22,25,26,28,31) else .42)
    if i in [1,11,19,20,25,30,31]:impact(now)
    for j,t in enumerate(landings.get(i,[])):click(now+t,(-1)**j*.32,.92 if i!=25 else .75)
for t in [6.8,25,43,57,73,88,104,133,147,162,190,216,251.6,282,297.7,343,358,387.1,406.2,449,454,475]:
    for step,m in enumerate((74,81,84)):
        place(fx,t+.105*step,tone(m,1.6,'glass'),.043/(1+step*.55),.34*(step-1))
for t in [1,24,74,294,387.1,454,475]:impact(t)
for t in [8,18.6,27,58,124.9,154,177,197,226.3,252,276,295,325,357,387,410,452,475]:air(t,.82,1.42)
# Two asymmetric cross delays and a diffuse room tail.
for lag,gain in [(.46875,.157),(.9375,.075)]:
    k=round(lag*sr);bed[k:]+=bed[:-k,::-1]*gain
for ch in [0,1]:
    ir=noise(1.85,230,5200)*np.exp(-tt(1.85)*4.6);ir[:1900]=0;ir/=np.linalg.norm(ir)
    for bank,ratio in ((bed,.18),(fx,.245)):
        bank[:,ch]+=ss.oaconvolve(bank[:,ch],ir)[:N]*ratio
duck=ss.fftconvolve(duck,ss.windows.hann(66)/32.5,mode='same')
bed*=np.repeat((.92-.41*duck).astype('f'),441)[:,None]
for bank in [bed,fx]:
    bank[-3*sr:]*=np.linspace(1,0,sr*3)[:,None]
save('score',bed);save('effects',fx)
mix=bed*.72+fx*.70+voice[:,None]*1.26
save('premaster',.99*np.tanh(mix))
