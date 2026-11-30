import sys, time; sys.path.insert(0, r'F:\ASSEMBLIE\built-different\audio')
from sfxlib import *
r=R('t')
x=r.standard_normal(SR)
t=time.time(); y=stft_gain(x, lambda f,t: np.ones((t.shape[0],f.shape[1]))); print('stft identity err dB', dB(np.max(np.abs(x-y))), round(time.time()-t,3),'s')
s=np.sin(2*np.pi*997*np.arange(SR*10)/SR)*lin(-23)
print('LUFS of -23 dBFS stereo 997Hz sine:', loudness(st(s))[0])
for nm in ('D3','A4','F#5'):
    f=note(nm); k=ks_pluck(f,1.5,r); p=partials(k,0.1,1.0,lo=f*0.8,hi=f*1.25,n=1)[0][0]; print('KS',nm,round(f,2),round(p,2),'cents',round(cents(p,f),2))
z=r.standard_normal(SR)*0.8; z[SR//2]=5
l=limit(z,-1.0); print('limit peak dB',dB(np.max(np.abs(l))))
print('pan center', pan(np.ones(3),0)[0], 'left', pan(np.ones(3),-1)[0])
t=time.time(); ir=room('factory'); print('factory ir', ir.shape, round(time.time()-t,2),'s', 'energy L/R', np.sum(ir**2,0))
t=time.time(); ir=room('warehouse'); print('warehouse ir', ir.shape, round(time.time()-t,2),'s')
t=time.time(); m=hit_body(plate_modes(90,200,1.4,r),'steel',3.0,r,beat=0.002); print('200-mode plate 3s', round(time.time()-t,2),'s')
t=time.time(); sh=shout(0.8,[(0,300),(0.2,420),(0.8,330)],[(0,'w'),(0.09,'a'),(0.8,'a')],'x'); print('shout',round(time.time()-t,2),'s')
# true peak sanity: 12 kHz sine phase 45deg => sample peak -3 dB
n=np.arange(SR); q=np.sin(2*np.pi*12000*n/SR+np.pi/4); print('sample pk',dB(np.max(np.abs(q))),'true pk',true_peak_db(q))
print('stoi self', stoi(x, x), 'stoi noise', stoi(x, r.standard_normal(SR)))
