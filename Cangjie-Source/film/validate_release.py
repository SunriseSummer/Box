"""Additional release checks. The optional QR test uses zxing-cpp."""
from pathlib import Path
import sys, json, subprocess as sp, re, hashlib
from PIL import Image
from io import BytesIO
from narrate import script,base
import zxingcpp
p=Path(sys.argv[1]) if len(sys.argv)>1 else base/'build/Cangjie-1.0.6.mp4'
data=json.loads((base/'build/sub.json').read_text())
subtitle=(base/'build/zh.srt').read_text().strip().split('\n\n')
assert len(data)==len(subtitle)
assert [x[2] for x in data]==[l for s in script() for l in s]
def seconds(x):
    h,m,s,f=map(int,re.split('[:,]',x))
    return h*3600+m*60+s+f/1000
last=0
for i,((a,b,txt),part) in enumerate(zip(data,subtitle)):
    n,t,s=part.splitlines()
    st,en=map(seconds,t.split(' --> '))
    assert int(n)==i+1 and s==txt and last<=st<en<=480
    assert abs(st-a)<.001 and abs(en-b)<.001
    last=en
print('Subtitles:',len(data),'cues, all timings and texts checked.',flush=True)
buf=sp.check_output(['ffmpeg','-loglevel','error','-ss','469.25','-i',str(p),'-frames:v','1','-c:v','png','-f','image2pipe','-'])
url=zxingcpp.read_barcode(Image.open(BytesIO(buf))).text
assert url=='https://cangjie-lang.cn/download/1.0.6'
print('QR check at 07:49.25:',url,flush=True)
out=sp.run(['ffmpeg','-hide_banner','-nostats','-i',str(p),'-vn','-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True,check=True).stderr
out=out.split('Summary:')[-1]
lufs=float(re.search(r'I:\s+([-0-9.]+) LUFS',out)[1])
peak=float(re.search(r'Peak:\s+([-0-9.]+) dBFS',out)[1])
print('Integrated loudness after AAC:',lufs,'LUFS. True peak:',peak,'dBTP.')
assert -17<lufs<-13 and peak<-.5
print('MP4 SHA-256:',hashlib.sha256(p.read_bytes()).hexdigest())
