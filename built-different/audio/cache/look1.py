from sheet import *
L=[]
for n in ('doctor_ravi_3','engineer_ravi_3','girls_ravi_3','kitchen_ravi_3','boys_dont_cry_ravi_4','lkk_ipa1_heera_1','waahc_ravi_0','builtdiff_heera_1'):
    x=load_vox(os.path.join(VOXDIR,n+'.wav')); L.append((n,x,[]))
sheet(L,os.path.join(CACHE,'look1.png'),fmin=80,fmax=9000,nfft=1024,rng=70)
