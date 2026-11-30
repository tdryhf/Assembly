import sys, glob, os; sys.path.insert(0, r'F:\ASSEMBLIE\built-different\audio')
from sfxlib import *
def info(path):
    x=load_vox(path); y,a=trim_silence(x)
    f0,v=f0_track(y); g=f0[f0>0]
    on=vowel_onset(y)
    e=np.sqrt(ndimage.gaussian_filter1d(zbp(y,250,3200)**2,S(0.010)))
    pk,_=signal.find_peaks(e,height=e.max()*0.15,distance=S(0.06))
    return y,dict(dur=len(y)/SR,on=on/SR,f0=np.median(g) if len(g) else 0,fmin=np.percentile(g,5) if len(g) else 0,fmax=np.percentile(g,95) if len(g) else 0,peaks=[round(p/SR,3) for p in pk],pv=[round(float(dB(e[p]/e.max())),1) for p in pk])
if __name__=='__main__':
    pats=sys.argv[1:]
    for p in pats:
        for f in sorted(glob.glob(os.path.join(VOXDIR,p+'.wav'))):
            y,d=info(f)
            print(f"{os.path.basename(f):26s} dur {d['dur']:.3f} on {d['on']:.3f} f0 {d['f0']:5.0f} [{d['fmin']:4.0f}-{d['fmax']:4.0f}] peaks {d['peaks']} {d['pv']}")
