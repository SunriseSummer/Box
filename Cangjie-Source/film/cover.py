"""Extract the closing shot directly from the final H.264 stream, without redrawing it."""
from pathlib import Path
import subprocess as sp
import sys
from PIL import Image
base=Path(__file__).resolve().parents[1]
movie=Path(sys.argv[1]) if len(sys.argv)>1 else base/'build/Cangjie-1.0.6.mp4'
out=base/'build/cover.jpg'
out.parent.mkdir(parents=True,exist_ok=True)
# 24 fps. Start at 07:55 and select offset 58, i.e. 07:57 + 10 frames.
rgb=sp.check_output(['ffmpeg','-v','error','-ss','475','-i',str(movie),
    '-map','0:v:0','-vf',r'select=eq(n\,58)','-frames:v','1','-pix_fmt','rgb24',
    '-f','rawvideo','-'])
assert len(rgb)==1920*1080*3
Image.frombytes('RGB',(1920,1080),rgb).save(out,quality=98,subsampling=0)
print(out)
