"""Generate the v0.12.3 mixed-slot architecture diagram (optional CairoSVG for PNG)."""
from pathlib import Path
from xml.sax.saxutils import escape
ROOT=Path(__file__).resolve().parents[1]
p=['<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="800" viewBox="0 0 1200 800"><rect width="1200" height="800" fill="#f2f5f4"/><defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10Z" fill="#587782"/></marker></defs>']
def rect(x,y,w,h,fill='#fff'):p.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{fill}" stroke="#bbcacc"/>')
def txt(x,y,t,size=20,bold=False,color='#233c47',anchor='start'):p.append(f'<text x="{x}" y="{y}" font-family="sans-serif" font-size="{size}" font-weight="{"bold" if bold else "normal"}" fill="{color}" text-anchor="{anchor}">{escape(t)}</text>')
def arr(path):p.append(f'<path d="{path}" fill="none" stroke="#587782" stroke-width="2.5" marker-end="url(#a)"/>')
txt(35,45,'LAN Quick Race • mixed human and CPU slots',31,True);txt(35,75,'v0.12.3  |  Rallycross prototype  |  one authoritative host, up to four vehicles',18)
rect(35,100,1130,375,'#e6eeeb');txt(55,133,'HOST / PLAYER 1',23,True)
for x,label,desc in [(60,'P1','Local keyboard'),(340,'P2','Remote UDP input'),(620,'AI 1','Route follower'),(900,'AI 2','Route follower')]:
    rect(x,158,240,82,'#fff');txt(x+120,190,label,23,True,anchor='middle');txt(x+120,218,desc,17,anchor='middle');arr(f'M{x+120} 240 V268')
rect(60,270,1080,78,'#507c70');txt(600,303,'VehicleSession • four full physics states + symmetric contacts',24,True,'#fff','middle');txt(600,329,'60 Hz • identical dynamics for humans and CPU • no independent client impulses',17,False,'#fff','middle')
arr('M330 348 V371');arr('M870 348 V371');rect(60,373,520,72);txt(80,403,'LanRace — 3 s countdown, ordered gates, laps',19,True);txt(80,427,'Host tick timing and authoritative standings',17)
rect(620,373,520,72);txt(640,403,'Snapshot + shared replay archive',19,True);txt(640,427,'All four vehicle poses and live race results',17)
arr('M880 445 V510 H600');rect(35,510,1130,86);txt(55,541,'CLIENT',22,True);txt(55,570,'Receives car poses + ordered standings; local camera and input only.',18);txt(1135,550,'UDP • 30 Hz nominal',18,True,anchor='end')
txt(35,633,'Allowed race compositions (2–4 total vehicles)',22,True)
for idx,(n,a) in enumerate([(1,3),(2,2),(3,1),(4,0)]):
    x=35+idx*285;rect(x,651,265,105);txt(x+15,680,f'{n} human + {a} AI',20,True)
    for j in range(4):
        xx=x+15+j*59;rect(xx,699,47,36,'#a6c9b7' if j<n else '#e6c78d');txt(xx+23,723,'P'+str(j+1) if j<n else 'AI',16,True,anchor='middle')
txt(35,784,'CPU driving is experimental; Speedway loops, recovery and ready flags are deferred.',15)
svg=ROOT/'docs/images/diagrams/lan_race_0123.svg';svg.write_text(''.join(p)+'</svg>')
try:
    import cairosvg
    cairosvg.svg2png(url=str(svg),write_to=str(ROOT/'docs/images/previews/lan_race_0123.png'))
except ImportError:print('Optional CairoSVG unavailable; SVG generated')
