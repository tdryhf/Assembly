"""Writes src/07-blueprint-grid.html (the drawing is generated, the rest is literal)."""
import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WL = 'rgba(255,255,255,0.92)'

def person(x, y, kind='std', s=1.0):
    g = [f'<g transform="translate({x} {y}) scale({s})" fill="none" stroke="{WL}" stroke-width="{2.2 / s:.2f}" stroke-linecap="round" stroke-linejoin="round">']
    body = '<path d="M -17 22 L -17 4 Q -17 -12 0 -12 Q 17 -12 17 4 L 17 22"></path>'
    head = '<circle cx="0" cy="-25" r="9.5"></circle>'
    if kind == 'wheel':
        g.append('<circle cx="0" cy="-27" r="9.5"></circle>')
        g.append('<path d="M -13 12 L -13 -2 Q -13 -14 0 -14 Q 13 -14 13 -2 L 13 6 L 22 6 L 22 18"></path>')
        g.append('<circle cx="-2" cy="16" r="11"></circle><circle cx="22" cy="24" r="3"></circle>')
    else:
        g.append(body); g.append(head)
    if kind == 'bun':
        g.append('<circle cx="0" cy="-38" r="4.5"></circle>')
    if kind == 'long':
        g.append('<path d="M -9.5 -28 Q -14 -12 -12 -6 M 9.5 -28 Q 14 -12 12 -6"></path>')
    if kind == 'glasses':
        g.append('<circle cx="-4.2" cy="-25" r="3"></circle><circle cx="4.2" cy="-25" r="3"></circle>')
    if kind == 'cap':
        g.append('<path d="M -9.5 -29 Q 0 -40 9.5 -29 L 17 -29"></path>')
    if kind == 'wrap':
        g.append('<path d="M -11 -27 Q -11 -42 0 -42 Q 11 -42 11 -27 M -6 -38 Q 0 -33 6 -38"></path>')
    if kind == 'cane':
        g.append('<path d="M 24 -4 L 24 22 M 24 -4 Q 24 -9 19 -9"></path>')
    if kind == 'pony':
        g.append('<path d="M 8 -31 Q 20 -30 18 -16"></path>')
    if kind == 'beard':
        g.append('<path d="M -7 -20 Q 0 -10 7 -20"></path>')
    g.append('</g>')
    return ''.join(g)

def plate(x0, y0, w, h, kinds, label):
    out = []
    out.append(f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" fill="rgba(255,255,255,0.04)" stroke="{WL}" stroke-width="2.5"></rect>')
    out.append(f'<rect x="{x0 + 14}" y="{y0 + 14}" width="{w - 28}" height="{h - 28}" fill="none" stroke="rgba(255,255,255,0.55)" stroke-width="1.2" stroke-dasharray="6 5"></rect>')
    # bevel lines at the corners (plate thickness)
    for (cx, cy, dx, dy) in [(x0, y0, 1, 1), (x0 + w, y0, -1, 1), (x0, y0 + h, 1, -1), (x0 + w, y0 + h, -1, -1)]:
        out.append(f'<line x1="{cx}" y1="{cy}" x2="{cx + 14 * dx}" y2="{cy + 14 * dy}" stroke="rgba(255,255,255,0.55)" stroke-width="1.2"></line>')
    cols, rows = 4, 3
    for i, k in enumerate(kinds):
        r, c = divmod(i, cols)
        px = x0 + 26 + (w - 52) * (c + 0.5) / cols
        py = y0 + 28 + (h - 56) * (r + 0.5) / rows + 6
        kind, s = k if isinstance(k, tuple) else (k, 1.0)
        out.append(person(px, py, kind, s * 1.22))
    # dimensions
    out.append(f'<g stroke="rgba(255,255,255,0.7)" stroke-width="1.2" fill="none">'
               f'<line x1="{x0}" y1="{y0 - 34}" x2="{x0 + w}" y2="{y0 - 34}"></line>'
               f'<line x1="{x0}" y1="{y0 - 44}" x2="{x0}" y2="{y0 - 8}"></line><line x1="{x0 + w}" y1="{y0 - 44}" x2="{x0 + w}" y2="{y0 - 8}"></line>'
               f'<path d="M {x0 + 10} {y0 - 39} L {x0} {y0 - 34} L {x0 + 10} {y0 - 29} M {x0 + w - 10} {y0 - 39} L {x0 + w} {y0 - 34} L {x0 + w - 10} {y0 - 29}"></path>'
               f'<line x1="{x0 - 34}" y1="{y0}" x2="{x0 - 34}" y2="{y0 + h}"></line>'
               f'<line x1="{x0 - 44}" y1="{y0}" x2="{x0 - 8}" y2="{y0}"></line><line x1="{x0 - 44}" y1="{y0 + h}" x2="{x0 - 8}" y2="{y0 + h}"></line>'
               f'<path d="M {x0 - 39} {y0 + 10} L {x0 - 34} {y0} L {x0 - 29} {y0 + 10} M {x0 - 39} {y0 + h - 10} L {x0 - 34} {y0 + h} L {x0 - 29} {y0 + h - 10}"></path></g>')
    out.append(f'<text x="{x0 + w / 2}" y="{y0 - 42}" fill="{WL}" font-family="IBM Plex Mono" font-size="15" font-weight="500" text-anchor="middle" style="paint-order: stroke" stroke="#123F80" stroke-width="8">{label[0]}</text>')
    out.append(f'<text x="{x0 - 42}" y="{y0 + h / 2}" fill="{WL}" font-family="IBM Plex Mono" font-size="15" font-weight="500" text-anchor="middle" transform="rotate(-90 {x0 - 42} {y0 + h / 2})" style="paint-order: stroke" stroke="#123F80" stroke-width="8">{label[1]}</text>')
    return ''.join(out)

same = ['std'] * 12
varied = [('bun', 1.0), ('glasses', 1.08), ('wheel', 1.0), ('cap', 0.82), ('long', 1.0), ('wrap', 1.05),
          ('cane', 1.0), ('pony', 0.8), ('beard', 1.1), ('std', 0.72), ('glasses', 0.95), ('long', 1.12)]

svg = ['<svg width="1240" height="560" viewBox="0 0 1240 560" style="position: absolute; left: 0; top: 452px; overflow: visible" aria-hidden="true">']
svg.append(plate(110, 70, 420, 320, same, ('PLATE A · 1 MOULD', '12 × SAME')))
svg.append(plate(712, 70, 420, 320, varied, ('PLATE B · RECAST', '12 × UNIQUE')))
# the recast arrow
svg.append(f'<g stroke="{WL}" stroke-width="2.5" fill="none"><path d="M 552 230 L 648 230"></path><path d="M 634 218 L 650 230 L 634 242"></path></g>')
svg.append(f'<text x="600" y="214" fill="{WL}" font-family="Barlow Condensed" font-size="22" font-weight="600" letter-spacing="3" text-anchor="middle">RECAST</text>')
svg.append(f'<text x="600" y="262" fill="rgba(255,255,255,0.7)" font-family="IBM Plex Mono" font-size="14" text-anchor="middle">REV. 2026</text>')
# callouts
svg.append(f'<g stroke="rgba(255,255,255,0.75)" stroke-width="1.2" fill="none"><path d="M 205 146 L 160 436 L 110 436"></path><circle cx="205" cy="146" r="4" fill="{WL}"></circle>'
           f'<path d="M 1010 262 L 1070 436 L 1132 436"></path><circle cx="1010" cy="262" r="4" fill="{WL}"></circle></g>')
svg.append(f'<text x="110" y="464" fill="{WL}" font-family="Barlow Condensed" font-size="27" font-weight="600" letter-spacing="1.5">FIG. 1 — OLD</text>')
svg.append(f'<text x="110" y="492" fill="rgba(255,255,255,0.8)" font-family="IBM Plex Mono" font-size="15.5">Cast from one mould. Every impression identical.</text>')
svg.append(f'<text x="1132" y="464" fill="{WL}" font-family="Barlow Condensed" font-size="27" font-weight="600" letter-spacing="1.5" text-anchor="end">FIG. 2 — NEW</text>')
svg.append(f'<text x="1132" y="492" fill="rgba(255,255,255,0.8)" font-family="IBM Plex Mono" font-size="15.5" text-anchor="end">Recast. No two impressions alike.</text>')
svg.append('</svg>')
SVG = ''.join(svg)

LBL = "font-family: 'IBM Plex Mono', monospace; font-size: 14px; font-weight: 500; letter-spacing: 0.12em; color: rgba(255,255,255,0.62)"
VAL = "font-family: 'Barlow Condensed', sans-serif; font-size: 34px; font-weight: 600; letter-spacing: 0.02em; line-height: 1.05; color: #FFFFFF"

def cell(label, value, extra=''):
    return (f'<div style="padding: 18px 20px 20px; display: flex; flex-direction: column; gap: 4px; {extra}">'
            f'<div style="{LBL}">{label}</div><div style="{VAL}">{value}</div></div>')

revs = ['Old societal norms are fading.', 'Stereotypes are changing over time.', 'People are challenging inherited beliefs.',
        'Society is moving towards more inclusive realities.', 'Perceptions of what is considered normal are evolving.']
rev_rows = ''.join(
    f'<div style="display: grid; grid-template-columns: 56px 1fr; border-top: 1px solid rgba(255,255,255,0.45)">'
    f'<div style="padding: 11px 0; text-align: center; font-family: \'Barlow Condensed\', sans-serif; font-size: 22px; font-weight: 600; border-right: 1px solid rgba(255,255,255,0.45)">{chr(65 + i)}</div>'
    f'<div style="padding: 11px 14px; font-family: \'IBM Plex Sans\', sans-serif; font-size: 21px; line-height: 1.3">{t}</div></div>'
    for i, t in enumerate(revs))

html = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>07 · Blueprint grid — Class 8-I assembly</title>
<link href="https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@500;600;700&family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:ital,wght@0,400;0,500;0,600;1,400&display=swap" rel="stylesheet">
<style>
body{{margin:0}}
</style>
</head>
<body>
<div id="poster" style="width: 1240px; height: 1754px; position: relative; overflow: hidden; background: #123F80; font-family: 'IBM Plex Sans', sans-serif; color: #FFFFFF">
  <img src="../tex/07-blueprint.jpg" alt="" style="position: absolute; inset: 0; width: 1240px; height: 1754px">
  <div style="position: absolute; inset: 0; background-image: linear-gradient(rgba(255,255,255,0.075) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.075) 1px, transparent 1px), linear-gradient(rgba(255,255,255,0.16) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.16) 1px, transparent 1px); background-size: 20px 20px, 20px 20px, 100px 100px, 100px 100px; background-position: 20px 17px, 20px 17px, 20px 17px, 20px 17px"></div>
  <div style="position: absolute; left: 36px; top: 36px; right: 36px; bottom: 36px; border: 2.5px solid rgba(255,255,255,0.9)"></div>
  <div style="position: absolute; left: 46px; top: 46px; right: 46px; bottom: 46px; border: 1px solid rgba(255,255,255,0.6)"></div>

  <div style="position: absolute; left: 76px; right: 76px; top: 72px; display: flex; justify-content: space-between; {LBL}; color: rgba(255,255,255,0.85); font-size: 15px">
    <div>CLASS 8-I · CLASS ASSEMBLY · DWG 8-I/2026</div>
    <div>FOR PARENTS’ INFORMATION</div>
  </div>

  <div style="position: absolute; left: 76px; top: 118px; display: flex; flex-direction: column">
    <div style="font-family: 'Barlow Condensed', sans-serif; font-size: 136px; font-weight: 700; line-height: 0.88; letter-spacing: 0.01em">CHANGING<br>STEREOTYPES</div>
    <div style="margin-top: 16px; font-family: 'Barlow Condensed', sans-serif; font-size: 40px; font-weight: 500; letter-spacing: 0.32em">OLD AND NEW</div>
  </div>

  <div style="position: absolute; left: 838px; top: 122px; width: 326px; box-sizing: border-box; padding: 18px 20px 20px; border: 1.5px solid rgba(255,255,255,0.8); background: rgba(10,40,90,0.35)">
    <div style="{LBL}">DEFINITION · ORIGIN</div>
    <div style="margin-top: 10px; font-size: 19px; line-height: 1.42"><span style="font-weight: 600; font-style: italic">stereotype</span> (n.) — first, a solid metal printing plate cast from a mould, made to print <span style="font-weight: 600">the same impression</span> again and again.</div>
  </div>

  {SVG}

  <div style="position: absolute; left: 76px; top: 1072px; width: 560px; display: flex; flex-direction: column; gap: 20px">
    <div style="display: flex; flex-direction: column; gap: 10px">
      <div style="{LBL}">GENERAL NOTES</div>
      <div style="font-size: 24px; line-height: 1.45">1. Dear Parents, this is to inform you that <span style="font-weight: 600">Class 8-I</span> will present its class assembly on <span style="font-weight: 600">Changing Stereotypes: Old and New</span>.</div>
      <div style="font-size: 24px; line-height: 1.45">2. Central theme: <span style="font-style: italic">a reflection on how perceptions evolve, norms dissolve, and people redefine what is considered normal.</span></div>
    </div>
    <div style="display: flex; flex-direction: column; gap: 8px">
      <div style="{LBL}">REVISIONS · KEY MESSAGES</div>
      <div style="border: 1.5px solid rgba(255,255,255,0.8); border-top: none">{rev_rows}</div>
    </div>
  </div>

  <div style="position: absolute; left: 676px; top: 1072px; width: 488px; display: flex; flex-direction: column; border: 2.5px solid rgba(255,255,255,0.9); background: rgba(10,40,90,0.35)">
    <div style="padding: 20px 20px 22px; border-bottom: 1.5px solid rgba(255,255,255,0.8)">
      <div style="{LBL}">PROJECT</div>
      <div style="margin-top: 6px; font-family: 'Barlow Condensed', sans-serif; font-size: 44px; font-weight: 700; line-height: 1">CHANGING STEREOTYPES:<br>OLD AND NEW</div>
    </div>
    <div style="display: grid; grid-template-columns: 1fr 1fr">
      {cell('EVENT', 'Class Assembly', 'border-right: 1px solid rgba(255,255,255,0.6); border-bottom: 1px solid rgba(255,255,255,0.6)')}
      {cell('PRESENTED BY', 'Class 8-I', 'border-bottom: 1px solid rgba(255,255,255,0.6)')}
      {cell('DATE', 'Fri, 11 Dec 2026', 'border-right: 1px solid rgba(255,255,255,0.6); border-bottom: 1px solid rgba(255,255,255,0.6)')}
      {cell('TIME', '9:05 – 9:25 AM', 'border-bottom: 1px solid rgba(255,255,255,0.6)')}
      {cell('VENUE', 'MP Hall, HXLS', 'border-right: 1px solid rgba(255,255,255,0.6)')}
      {cell('SHEET', '1 of 1', '')}
    </div>
    <div style="padding: 18px 20px 20px; border-top: 1.5px solid rgba(255,255,255,0.8); display: flex; justify-content: space-between; align-items: center">
      <div style="{LBL}; color: rgba(255,255,255,0.85)">DRAWN BY: CLASS 8-I</div>
      <div style="{LBL}; color: rgba(255,255,255,0.85)">SCALE: 1:1 · NTS</div>
    </div>
  </div>
</div>
</body>
</html>
'''
open(os.path.join(ROOT, 'src', '07-blueprint-grid.html'), 'w').write(html)
print('written')
