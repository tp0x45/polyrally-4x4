"""Reproduce the release gate diagram (optional CairoSVG for the PNG)."""
from pathlib import Path
from html import escape
import json
ROOT=Path(__file__).resolve().parents[1]
items=['<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="720" viewBox="0 0 1200 720">','<rect width="1200" height="720" fill="#122430"/>']
def txt(x,y,s,size=20,color='#e4edf0',bold=False):
    items.append(f'<text x="{x}" y="{y}" font-family="DejaVu Sans,sans-serif" font-size="{size}" fill="{color}" font-weight="{"bold" if bold else "normal"}">{escape(s)}</text>')
def rect(x,y,w,h,fill):items.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{fill}"/>')
txt(40,48,'POLY RALLY 4×4  /  RELEASE READINESS',29,bold=True);txt(40,80,'v0.13.0  •  Regression evidence and remaining physical acceptance',18,'#a9c7d6')
for i,(n,label) in enumerate([('179 / 179','unit tests'),('14 / 14','stub integration runs'),('42 / 42','solo AI finishes'),('0 / 723','unexpected passive props')]):
    x=40+i*285;rect(x,108,265,106,'#254739');txt(x+18,150,n,30,'#b5e5bf',True);txt(x+18,187,label,17)
rect(40,242,552,350,'#203542');rect(608,242,552,350,'#203542');txt(62,280,'IMPLEMENTED HARDENING',21,'#a8d4cc',True);txt(630,280,'OPEN RC ACCEPTANCE',21,'#f2cb86',True)
for i,(a,b) in enumerate([('Local data','Validated records and whole ghost traces'),('LAN lobby','Ordered requests and acknowledgments'),('Failure UX','Persistent reason on screen'),('Rendering','Lazy road occluder preparation')]):
    y=323+i*70;txt(64,y,a,20,bold=True);txt(64,y+26,b,17,'#bfd0d8')
for i,(a,b) in enumerate([('Real SDL','All cameras, cockpits, tracks and audio'),('Performance','Matched F11 runs and visual hitching'),('Physical LAN','Two and four PCs, contacts and recovery'),('Distribution','Native Linux / Windows builds')]):
    y=323+i*70;txt(630,y,a,20,bold=True);txt(630,y+26,b,17,'#bfd0d8')
rect(40,616,1120,68,'#314958');txt(64,658,'v0.13.0  →  v1.0.0-rc1 after critical fixes  →  stable after physical acceptance',21,bold=True)
items.append('</svg>')
p=ROOT/'docs/images/diagrams/release_review_0130.svg';p.write_text('\n'.join(items)+'\n')
try:
    import cairosvg
    cairosvg.svg2png(url=str(p),write_to=str(ROOT/'docs/images/previews/release_review_0130.png'))
except ImportError:pass
