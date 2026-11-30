# Usage: python tools/seamdiff.py video.mp4 a b out.png  -> amplified |frame a - frame b| (full res)
import subprocess, sys
from PIL import Image, ImageChops
f,a,b,out=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]
def fr(n):
    raw=subprocess.run(['ffmpeg','-loglevel','error','-i',f,'-vf','select=eq(n\\,%d)'%n,'-vsync','0','-frames:v','1','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout
    return Image.frombytes('RGB',(1920,1080),raw)
d=ImageChops.difference(fr(a),fr(b)).point(lambda v:min(255,v*8))
d.save(out); print('bbox',d.getbbox())
