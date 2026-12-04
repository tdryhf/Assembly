"""
make_pptx.py : the Class 8-I assembly deck.
    slide 1     the BUILT DIFFERENT walk-in film: full screen, starts by itself, loops until you move on
    slides 2-5  THOUGHT OF THE DAY (../thought-of-the-day): one slide per clicker beat; each starts by itself, plays once
                and stays on its last frame, and the next slide's video opens on exactly that frame, so a click never shows a seam

    python3 tools/make_pptx.py [--video renders/film/built_different_animatic.mp4] [--out Class-8-I-Assembly.pptx] [--poster 1340]
                               [--totd ../thought-of-the-day/video]   (--totd=none leaves the thought slides out)
Re-run it with the final 1080p film when that exists. --poster is the film frame shown in the editor thumbnail.
"""
import os, sys, subprocess, tempfile, zipfile, shutil, re
from lxml import etree
from pptx import Presentation
from pptx.util import Emu
from pptx.dml.color import RGBColor
from pptx.oxml.ns import qn

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
opt = dict(x[2:].split('=', 1) for x in sys.argv[1:] if x.startswith('--') and '=' in x)
video = os.path.join(ROOT, opt.get('video', 'renders/film/built_different_animatic.mp4'))
out = os.path.join(ROOT, opt.get('out', 'Class-8-I-Assembly.pptx'))
poster_frame = int(opt.get('poster', 1340))   # S18: CLASS 8-I ASSEMBLY / BUILT DIFFERENT
totd_dir = opt.get('totd', '../thought-of-the-day/video')
totd_dir = None if totd_dir == 'none' else os.path.normpath(os.path.join(ROOT, totd_dir))

P = 'http://schemas.openxmlformats.org/presentationml/2006/main'
tmp = tempfile.mkdtemp()


def duration_ms(path):
    return int(round(float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of',
                                                    'default=nw=1:nk=1', path]).decode()) * 1000))


def frame_png(path, n, name):
    png = os.path.join(tmp, name)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', path, '-vf', 'select=eq(n\\,%d)' % n, '-frames:v', '1', png], check=True)
    return png


def set_timing(slide, spid, dur_ms, loop):
    """Start: Automatically (+ Loop until Stopped when loop), what PowerPoint itself writes for those settings.
    Without loop the video plays once and stays on its last frame (Rewind after playing is off)."""
    rep = ' repeatCount="indefinite"' if loop else ''
    timing = etree.fromstring(f'''
<p:timing xmlns:p="{P}"><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst>
  <p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst>
    <p:par><p:cTn id="3" fill="hold"><p:stCondLst><p:cond delay="indefinite"/><p:cond evt="onBegin" delay="0"><p:tn val="2"/></p:cond></p:stCondLst>
    <p:childTnLst><p:par><p:cTn id="4" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>
      <p:par><p:cTn id="5" presetID="1" presetClass="mediacall" presetSubtype="0" fill="hold" nodeType="afterEffect">
        <p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>
          <p:cmd type="call" cmd="playFrom(0.0)"><p:cBhvr><p:cTn id="6" dur="{dur_ms}" fill="hold"/><p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl></p:cBhvr></p:cmd>
        </p:childTnLst></p:cTn></p:par>
    </p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par>
  </p:childTnLst></p:cTn>
  <p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst>
  <p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst></p:seq>
  <p:video><p:cMediaNode vol="80000"><p:cTn id="7"{rep} fill="hold" display="0">
    <p:stCondLst><p:cond delay="indefinite"/></p:stCondLst></p:cTn><p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl></p:cMediaNode></p:video>
</p:childTnLst></p:cTn></p:par></p:tnLst></p:timing>'''.strip(), etree.XMLParser(remove_blank_text=True))
    sld = slide._element
    for old in sld.findall(qn('p:timing')): sld.remove(old)
    ext = sld.find(qn('p:extLst'))
    if ext is not None: ext.addprevious(timing)
    else: sld.append(timing)


def video_slide(prs, path, poster, name, descr, notes, loop):
    s = prs.slides.add_slide(prs.slide_layouts[6])            # blank
    s.background.fill.solid(); s.background.fill.fore_color.rgb = RGBColor(0, 0, 0)
    mv = s.shapes.add_movie(path, 0, 0, prs.slide_width, prs.slide_height, poster_frame_image=poster, mime_type='video/mp4')
    mv.name = name
    mv._element.nvPicPr.cNvPr.set('descr', descr)
    s.notes_slide.notes_text_frame.text = notes
    dur = duration_ms(path)
    set_timing(s, mv.shape_id, dur, loop)
    return dur


prs = Presentation()
prs.slide_width, prs.slide_height = Emu(12192000), Emu(6858000)   # 16:9, 13.333 x 7.5 in
made = []

# ---- slide 1: the walk-in film
d = video_slide(prs, video, frame_png(video, poster_frame, 'poster.png'), 'BUILT DIFFERENT walk-in film',
                'BUILT DIFFERENT: the Class 8-I assembly walk-in film (58 s loop)',
                'Walk-in film. It starts by itself and loops until you move on. '
                'Press the right-arrow key or the clicker to go to the next slide.', loop=True)
made.append(('film', d))

# ---- slides 2-5: THOUGHT OF THE DAY, one slide per clicker beat
TOTD = [
    ('totd-beat1.mp4', 'Thought of the Day 1/4: the page',
     'A sheet of school paper floats down and lands; "Thought of the Day" writes itself in pencil.',
     'THOUGHT OF THE DAY  (1 of 4)\n'
     'It starts by itself: a page floats down and the heading writes itself (3 s).\n'
     'SAY: "And now, the Thought of the Day."\n'
     'Then CLICK.'),
    ('totd-beat2.mp4', 'Thought of the Day 2/4: You were born an ORIGINAL',
     '"You were born an ORIGINAL" is written on the page, every letter of ORIGINAL in a different hand and colour, ending in a thumbprint.',
     'THOUGHT OF THE DAY  (2 of 4)\n'
     '"You were born an ORIGINAL" writes itself, one note of our theme for every word and letter, and a thumbprint as the full stop (6 s).\n'
     'SAY, slowly, once the thumbprint lands: "You were born an original."\n'
     'Then CLICK.'),
    ('totd-beat3.mp4', 'Thought of the Day 3/4: the copier',
     'A photocopier copies the page again and again, each copy of the previous copy, until thousands of identical grey blurs fill the screen.',
     'THOUGHT OF THE DAY  (3 of 4)\n'
     'A photocopier copies the page. Then it copies the copy, and the copy of the copy... faster and faster, until the screen is an '
     'endless wall of identical grey smudges (11 s). Let it run: do not talk over it.\n'
     'When it goes quiet, SAY (optional): "Copy a copy of a copy... and this is what you get."\n'
     'Then CLICK.'),
    ('totd-beat4.mp4', 'Thought of the Day 4/4: Don\'t die a copy',
     'The lights go out, the original page bursts out of the last copy, every copy turns into a colourful original, and '
     '"DON\'T DIE A COPY" slams onto the page. John Mason.',
     'THOUGHT OF THE DAY  (4 of 4)\n'
     'The lights die, the original bursts out of the last copy, every grey copy flips into a colourful original, and the words '
     'slam in: DON\'T. DIE. A. COPY. Then a thumbprint (8 s).\n'
     'SAY, loud and clear, after the thumbprint: "Don\'t die a copy." Pause. "John Mason."\n'
     'The page stays up. CLICK when you move on to the next part of the assembly.'),
]
if totd_dir and all(os.path.exists(os.path.join(totd_dir, f)) for f, *_ in TOTD):
    for k, (f, name, descr, notes) in enumerate(TOTD):
        path = os.path.join(totd_dir, f)
        # poster = the video's first frame = the previous slide's last frame: entering the slide shows no change at all
        d = video_slide(prs, path, frame_png(path, 0, 'totd%d.png' % k), name, descr, notes, loop=False)
        made.append((f, d))
elif totd_dir:
    print('thought of the day videos not found in', totd_dir, '(render them: node tools/render.cjs in thought-of-the-day/)')

prs.save(out)

# ---- no media controls bar in the slide show (presProps), media stored uncompressed
z = zipfile.ZipFile(out); props = z.read('ppt/presProps.xml').decode('utf-8'); z.close()
P14 = 'http://schemas.microsoft.com/office/powerpoint/2010/main'
show = (f'<p:showPr showNarration="1"><p:sldAll/><p:penClr><a:prstClr val="red"/></p:penClr><p:extLst>'
        f'<p:ext uri="{{2FDB2607-1784-4EEB-B798-7EB5836EED8A}}"><p14:showMediaCtrls xmlns:p14="{P14}" val="0"/></p:ext>'
        f'</p:extLst></p:showPr>')
if '<p:showPr' not in props:
    m = re.search(r'<p:presentationPr[^>]*?(/?)>', props)
    if m.group(1) == '/':
        props = props[:m.start()] + m.group(0)[:-2] + '>' + show + '</p:presentationPr>' + props[m.end():]
    else:
        props = props[:m.end()] + show + props[m.end():]
    if 'xmlns:a=' not in props[:400]:
        props = props.replace('<p:presentationPr ', '<p:presentationPr xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" ', 1)
fixed = out + '.tmp'
with zipfile.ZipFile(out) as zi, zipfile.ZipFile(fixed, 'w', zipfile.ZIP_DEFLATED) as zo:
    for it in zi.infolist():
        data = props.encode('utf-8') if it.filename == 'ppt/presProps.xml' else zi.read(it.filename)
        ct = zipfile.ZIP_STORED if it.filename.startswith('ppt/media/') else zipfile.ZIP_DEFLATED
        zo.writestr(it, data, compress_type=ct)
os.replace(fixed, out)
shutil.rmtree(tmp)
print(out, '%.1f MB' % (os.path.getsize(out) / 1e6))
for k, (f, d) in enumerate(made):
    print('  slide %d: %s  %.1f s%s' % (k + 1, f, d / 1000, '  (loops)' if k == 0 else ''))
