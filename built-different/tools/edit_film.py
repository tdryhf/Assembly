"""
edit_film.py : cut the whole film from the shot renders and mux the soundtrack.
    python3 tools/edit_film.py [quality ...] [--size 960x540] [--crf 20] [--out renders/film/built_different_animatic.mp4]
For each shot the first quality that has every frame is used (default: final, still, preview, anim, draft).
"""
import os, sys, json, subprocess, tempfile, shutil
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ff import ffmpeg
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
a = [x for x in sys.argv[1:] if not x.startswith('--')]
opt = dict(x[2:].split('=', 1) for x in sys.argv[1:] if x.startswith('--') and '=' in x)
quals = a or ['final', 'still', 'preview', 'anim', 'draft']
W, H = map(int, opt.get('size', '960x540').split('x'))
out = os.path.join(ROOT, opt.get('out', 'renders/film/built_different_animatic.mp4'))
TL = json.load(open(os.path.join(ROOT, 'timeline.json'), encoding='utf-8'))
tmp = tempfile.mkdtemp()
try:
    for s in TL['shots']:
        src = None
        for q in quals:
            d = os.path.join(ROOT, 'renders', s['id'], q, 'png')
            if all(os.path.exists(os.path.join(d, '%04d.png' % f)) for f in range(s['len'])):
                src = d; break
            mp4 = os.path.join(ROOT, 'renders', s['id'], q, '%s_%s.mp4' % (s['id'], q))
            if os.path.exists(mp4):          # PNGs gone (e.g. a fresh machine): use the shot's encoded MP4
                d = os.path.join(tmp, 'mp4_%s_%s' % (s['id'], q)); os.makedirs(d)
                subprocess.run([ffmpeg(), '-loglevel', 'error', '-i', mp4, '-start_number', '0',
                                os.path.join(d, '%04d.png')], check=True)
                if len(os.listdir(d)) == s['len']: src = d; label = os.path.relpath(mp4, ROOT); break
        if src is None: raise SystemExit('no complete render for ' + s['id'])
        print(s['id'], '<-', label if src.startswith(tmp) else os.path.relpath(src, ROOT))
        for f in range(s['len']):
            im = Image.open(os.path.join(src, '%04d.png' % f)).convert('RGB')
            if im.size != (W, H): im = im.resize((W, H), Image.LANCZOS)
            im.save(os.path.join(tmp, '%04d.png' % (s['start'] + f)), compress_level=1)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    subprocess.run([ffmpeg(), '-y', '-loglevel', 'error', '-framerate', '24', '-i', os.path.join(tmp, '%04d.png'),
                    '-i', os.path.join(ROOT, 'audio', 'built_different_master.wav'), '-c:v', 'libx264', '-preset', 'slow',
                    '-crf', opt.get('crf', '20'), '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '256k', '-shortest',
                    '-movflags', '+faststart', out], check=True)
    print(out)
finally:
    shutil.rmtree(tmp)
