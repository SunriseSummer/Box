"""Inspect the delivered container and fully decode both tracks."""
import subprocess as sp, json,sys
from pathlib import Path
p=Path(sys.argv[1]) if len(sys.argv)>1 else Path('build/Cangjie-1.0.6.mp4')
a=json.loads(sp.check_output(['ffprobe','-loglevel','error','-show_streams','-show_format','-show_chapters','-of','json',str(p)]))
v,s=a['streams'][:2]
assert (v['codec_name'],v['width'],v['height'],v['pix_fmt'],v['r_frame_rate'],int(v['nb_frames']))==('h264',1920,1080,'yuv420p','24/1',11520)
assert (s['codec_name'],s['sample_rate'],s['channels'])==('aac','48000',2)
assert all(abs(float(t['duration'])-480)<.05 for t in [v,s,a['format']])
assert len(a['chapters'])==12
sp.run(['ffmpeg','-v','error','-xerror','-threads','3','-i',str(p),'-map','0:v:0','-map','0:a:0','-f','null','-'],check=True)
print('PASS  11520 frames, 1920x1080, 24 fps, 480 seconds, stereo audio, 12 chapters.')
