"""Render independent H.264 scenes. Rebuild only the changed scene numbers if needed."""
from visual import *
import subprocess as sp, time, sys
from multiprocessing import get_context
from pathlib import Path
outdir=base/'build/scenes';outdir.mkdir(exist_ok=True)
def job(sc):
    start=time.monotonic();out=outdir/f'{sc:02}.mp4';p=out.with_suffix('.tmp.mp4')
    with sp.Popen(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','bgra','-s','1920x1080','-r',str(FPS),'-i','-','-an','-threads','2','-filter_threads','1','-vf','scale=out_color_matrix=bt709,format=yuv420p','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-c:v','libx264','-preset','veryfast','-crf','19.5','-g','48','-movflags','+faststart',str(p)],stdin=sp.PIPE) as proc:
        for i in range(15*FPS):
            proc.stdin.write(frame(sc,i/FPS))
        proc.stdin.close()
        if proc.wait():raise RuntimeError('ffmpeg failed')
    p.replace(out)
    print('scene',sc,'seconds',round(time.monotonic()-start,2),'MB',round(out.stat().st_size/1e6,2),flush=True)
if __name__=='__main__':
    args=list(map(int,sys.argv[1:])) or list(range(32))
    with get_context('fork').Pool(min(len(args),int(os.environ.get('JOBS','5')))) as pool:
        pool.map(job,args,chunksize=1)
