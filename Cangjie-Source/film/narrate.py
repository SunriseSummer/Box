"""Optional re-recording. Rendering needs only the included takes and timing data."""
from pathlib import Path
import sys, asyncio, json, hashlib, re
base=Path(__file__).resolve().parents[1]
dst=base/'assets/takes'
voice='zh-CN-YunyangNeural'
def script():
    scenes=[]
    for line in (base/'film/script.txt').read_text().splitlines():
        if line.startswith('#'):scenes.append([])
        elif line.strip():scenes[-1].append(line.strip())
    return scenes
def norm(line):
    return ''.join(x for x in line if x.isalnum()).lower()
def word_by_line(lines,words):
    text=''.join(norm(a) for a in lines)
    returned=''.join(norm(w['text']) for w in words)
    assert text==returned,(text,returned)
    start=[];n=0;idx=0;cnt=0
    for line in lines:
        while idx<len(words) and cnt+len(norm(words[idx]['text']))<=n:
            cnt+=len(norm(words[idx]['text']));idx+=1
        start.append(words[idx]['offset']/1e7)
        n+=len(norm(line))
    return start
async def synth(i,lim):
    import edge_tts
    async with lim:
        lines=script()[i];text=''.join(lines)
        name=dst/f'{i:02d}.mp3';tim=dst/f'{i:02d}.json'
        fingerprint=hashlib.sha256(text.encode()).hexdigest()
        if name.exists() and tim.exists() and json.loads(tim.read_text())['sha256']==fingerprint:return
        rate=0
        for tries in range(6):
            try:
                data=bytearray();words=[]
                obj=edge_tts.Communicate(text,voice,rate=f'{rate:+d}%',boundary='WordBoundary',connect_timeout=15,receive_timeout=60)
                async for b in obj.stream():
                    if b['type']=='audio':data.extend(b['data'])
                    elif b['type']=='WordBoundary':
                        words.append({key:b[key] for key in ('text','offset','duration')})
                last=(words[-1]['offset']+words[-1]['duration'])/1e7
                dur=last-words[0]['offset']/1e7
                if tries<2 and (dur>14.51 or dur<11.35):
                    newrate=max(-8,min(16,round((100+rate)*dur/13.85)-100))
                    if abs(newrate-rate)>1:rate=newrate;continue
                word_by_line(lines,words)
                name.write_bytes(data)
                tim.write_text(json.dumps(dict(voice=voice,rate=rate,sha256=fingerprint,words=words),ensure_ascii=False,indent=1))
                print(i,rate,round(dur,2),len(words),flush=True);return
            except AssertionError as err:
                print(i,'text alignment',err,flush=True);return
            except Exception as err:
                print(i,type(err).__name__,flush=True)
                if tries==5:raise
                await asyncio.sleep(2+tries*2)
async def main():
    dst.mkdir(exist_ok=True,parents=True)
    lim=asyncio.Semaphore(3)
    numbers=list(map(int,sys.argv[1:])) or list(range(len(script())))
    await asyncio.gather(*(synth(i,lim) for i in numbers))
if __name__=='__main__':asyncio.run(main())
