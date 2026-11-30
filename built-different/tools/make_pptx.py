"""
make_pptx.py : the assembly deck's first slide = the walk-in film, full screen, starts by itself, loops until you move on.
    python3 tools/make_pptx.py [--video renders/film/built_different_animatic.mp4] [--out Class-8-I-Assembly.pptx] [--poster 1340]
Re-run it with the final 1080p film when that exists. --poster is the film frame shown in the editor thumbnail.
"""
import os, sys, copy, subprocess, tempfile
from lxml import etree
from pptx import Presentation
from pptx.util import Emu, Inches
from pptx.dml.color import RGBColor
from pptx.oxml.ns import qn

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
opt = dict(x[2:].split('=', 1) for x in sys.argv[1:] if x.startswith('--') and '=' in x)
video = os.path.join(ROOT, opt.get('video', 'renders/film/built_different_animatic.mp4'))
out = os.path.join(ROOT, opt.get('out', 'Class-8-I-Assembly.pptx'))
poster_frame = int(opt.get('poster', 1340))   # S18: CLASS 8-I ASSEMBLY / BUILT DIFFERENT
dur_ms = int(round(float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of',
                                                  'default=nw=1:nk=1', video]).decode()) * 1000))

tmp = tempfile.mkdtemp()
poster = os.path.join(tmp, 'poster.png')
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', video, '-vf', 'select=eq(n\\,%d)' % poster_frame, '-frames:v', '1', poster],
               check=True)

prs = Presentation()
prs.slide_width, prs.slide_height = Emu(12192000), Emu(6858000)   # 16:9, 13.333 x 7.5 in
s = prs.slides.add_slide(prs.slide_layouts[6])            # blank
s.background.fill.solid(); s.background.fill.fore_color.rgb = RGBColor(0, 0, 0)
mv = s.shapes.add_movie(video, 0, 0, prs.slide_width, prs.slide_height, poster_frame_image=poster, mime_type='video/mp4')
mv.name = 'BUILT DIFFERENT walk-in film'
mv._element.nvPicPr.cNvPr.set('descr', 'BUILT DIFFERENT: the Class 8-I assembly walk-in film (58 s loop)')
s.notes_slide.notes_text_frame.text = ('Walk-in film. It starts by itself and loops until you move on. '
                                       'Press the right-arrow key or the clicker to go to the next slide.')

# --- timing: Start Automatically + Loop until Stopped (what PowerPoint itself writes for those two settings)
spid = mv.shape_id
P = 'http://schemas.openxmlformats.org/presentationml/2006/main'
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
  <p:video><p:cMediaNode vol="80000"><p:cTn id="7" repeatCount="indefinite" fill="hold" display="0">
    <p:stCondLst><p:cond delay="indefinite"/></p:stCondLst></p:cTn><p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl></p:cMediaNode></p:video>
</p:childTnLst></p:cTn></p:par></p:tnLst></p:timing>'''.strip(), etree.XMLParser(remove_blank_text=True))
sld = s._element
for old in sld.findall(qn('p:timing')): sld.remove(old)
ext = sld.find(qn('p:extLst'))
if ext is not None: ext.addprevious(timing)
else: sld.append(timing)

prs.save(out)

import zipfile, shutil
z = zipfile.ZipFile(out); names = z.namelist()
props = z.read('ppt/presProps.xml').decode('utf-8')
z.close()
P14 = 'http://schemas.microsoft.com/office/powerpoint/2010/main'
show = (f'<p:showPr showNarration="1"><p:sldAll/><p:penClr><a:prstClr val="red"/></p:penClr><p:extLst>'
        f'<p:ext uri="{{2FDB2607-1784-4EEB-B798-7EB5836EED8A}}"><p14:showMediaCtrls xmlns:p14="{P14}" val="0"/></p:ext>'
        f'</p:extLst></p:showPr>')
if '<p:showPr' not in props:
    import re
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
print(out, '%.1f MB' % (os.path.getsize(out) / 1e6), 'video %d ms, shape %d' % (dur_ms, spid))
