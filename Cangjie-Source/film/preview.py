import sys
from visual import frame,base
from PIL import Image
d=base/'build/shots';d.mkdir(exist_ok=True)
def snap(i,t):
    a=frame(i,t)
    return Image.frombytes('RGB',(1920,1080),a,'raw','BGRX')
if __name__=='__main__':
    for s in sys.argv[1:]:
        if ':' in s:
            i,t=s.split(':')
            snap(int(i),float(t)).save(d/(s.replace(':','_')+'.jpg'),quality=96)
        else:
            i=int(s)
            for j,t in enumerate([3.5,8.48,12.73]):
                snap(i,t).resize((640,360),Image.Resampling.LANCZOS).save(d/f'{i:02}-{j}.jpg',quality=92)
