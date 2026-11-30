import sys; sys.path.insert(0, r'F:\ASSEMBLIE\built-different\audio')
from sfxlib import *
from PIL import Image
def sheet(items, path, cols=2, w=700, h=230, **kw):
    """items = [(title, signal, marks)]"""
    ims=[]
    for i,(t,x,m) in enumerate(items):
        p=os.path.join(CACHE,f'_tmp_{os.getpid()}_{i}.png'); spectrogram_png(x,p,title=t,w=w,h=h,marks=m,**kw); ims.append(Image.open(p).convert('RGB').copy()); os.remove(p)
    W,H=ims[0].size; rows=(len(ims)+cols-1)//cols
    out=Image.new('RGB',(W*cols,H*rows))
    for i,im in enumerate(ims): out.paste(im,((i%cols)*W,(i//cols)*H))
    out.save(path); print(path,out.size)
