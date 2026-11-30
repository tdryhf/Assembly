# Mean abs luma step between consecutive frames (cosmos half), for every frame incl. the wrap 599->0.
import subprocess, sys, numpy as np
f=sys.argv[1]
raw=subprocess.run(['ffmpeg','-loglevel','error','-i',f,'-vf','scale=480:270','-f','rawvideo','-pix_fmt','gray','-'],capture_output=True).stdout
v=np.frombuffer(raw,np.uint8).reshape(-1,270,480).astype(np.int16)[:,:,250:]
n=len(v); d=np.array([np.abs(v[(i+1)%n]-v[i]).mean() for i in range(n)])
fps=n/10; kf=[i for i in range(n) if (i+1)%int(fps)==0]
print(f'{f}: n={n}  median step {np.median(d):.2f}  seam {d[-1]:.2f}  mean at keyframe steps {d[kf[:-1]].mean():.2f}  max non-seam {d[:-1].max():.2f} @ {d[:-1].argmax()}')
print('  seam rank among all steps: %d of %d' % ((d>d[-1]).sum()+1, n))
