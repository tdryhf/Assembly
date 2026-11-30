import sys, os, subprocess, tempfile; sys.path.insert(0, r'F:\ASSEMBLIE\built-different\audio')
from sfxlib import *
PHR=["doctor","engineer","girls","kitchen","girls kitchen","boys don't cry","rockstar","cricketer","painter","filmmaker","coder","dancer","anything","class eighty one","built different",
     "built different built different","wow","teacher","lawyer","banker","manager","actor","driver","builder","singer","farmer","boys don't try","girls can't cook","class ninety one","class eighty two","build the fence","bill is different","something","everything","nothing","chicken","pitcher","camera","water","daughter","pioneer","rock star"]
def asr(items, phrases=None):
    """items=[(name, signal48k)] -> list of (name,text,conf,alts)"""
    d=os.path.join(CACHE,'asr'); os.makedirs(d,exist_ok=True)
    fl=[]
    for n,x in items:
        y=resample_poly(mono(x),1,3); y=np.concatenate([np.zeros(5600),nrm(y,0.6),np.zeros(9600)])
        y=y+1e-4*np.random.default_rng(1).standard_normal(len(y))
        p=os.path.join(d,n+'.wav'); sf.write(p,y,16000,subtype='PCM_16'); fl.append(p)
    lp_=os.path.join(d,'_list.txt'); pp=os.path.join(d,'_phr.txt')
    open(lp_,'w',encoding='utf-8').write('\n'.join(fl)); open(pp,'w',encoding='utf-8').write('\n'.join(phrases or PHR))
    o=subprocess.run(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',os.path.join(HERE,'asr_check.ps1'),'-List',lp_,'-Phrases',pp],capture_output=True,text=True)
    if o.stderr.strip(): print(o.stderr[:800])
    return [tuple(l.split('\t')) for l in o.stdout.strip().splitlines()]
if __name__=='__main__':
    names=sys.argv[1:]
    for row in asr([(n,load_vox(os.path.join(VOXDIR,n+'.wav'))) for n in names]): print(row)
