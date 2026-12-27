"""Reproduce the v0.12.7 documentation schematic (optional CairoSVG for PNG)."""
from pathlib import Path
import html
root=Path(__file__).resolve().parents[1]
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="650" viewBox="0 0 1120 650"><rect width="1120" height="650" fill="#f3f5f2"/><g font-family="DejaVu Sans, sans-serif" fill="#263b48">']
def text(x,y,t,size=17,weight='normal',color='#263b48'):
    svg.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{color}">{html.escape(t)}</text>')
def panel(x,y,w,h,title,lines):
    svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="9" fill="#fff" stroke="#b5c4c5"/><rect x="{x}" y="{y}" width="{w}" height="43" rx="9" fill="#314c5b"/>')
    text(x+16,y+28,title,19,'bold','#fff')
    for i,line in enumerate(lines):text(x+16,y+73+i*27,line,16)
def arrow(x,y,x2,y2):
    svg.append(f'<path d="M{x} {y} L{x2} {y2}" stroke="#528e80" stroke-width="3" fill="none" marker-end="url(#a)"/>')
svg.append('<defs><marker id="a" markerWidth="8" markerHeight="8" refX="7" refY="3" orient="auto"><path d="M0 0 L7 3 L0 6Z" fill="#528e80"/></marker></defs>')
text(30,39,'POLY RALLY 4×4  /  LAN SESSION SETUP & RECOVERY',27,'bold');text(30,66,'v0.12.7   •   Implemented control flow; not a game screenshot',16)
panel(30,100,330,213,'01  HOST / JOIN SETUP',['Garage → LAN Multiplayer','Host: stage, mode, humans, AI','Client: IPv4 and own vehicle','Enter → existing LAN lobby','F5 / I / R / P remain host-only'])
panel(395,100,330,213,'02  AUTHORITATIVE HOST',['60 Hz full physics and contacts','Rallycross or Coastal GP race','U request → safe anchor search','Restore pose + checkpoint mark','Race: +5 s per successful recovery'])
panel(760,100,330,213,'03  CLIENT / REPLAY',['Own camera, car and controls','UDP command + recovery request','Snapshot + acknowledgement','45 ms interpolation delay','Host archives all vehicle poses'])
arrow(360,209,393,209);arrow(725,209,758,209)
panel(30,351,510,245,'RECOVERY — NO CHECKPOINT SKIP',['Safe anchor sampled at 4 Hz','Avoid occupied restore positions','Preserve boost and stunt progress','Rollback to anchor checkpoint / lap mark','Suppress gate crossing on teleport tick','Finished or paused drivers cannot recover'])
panel(580,351,510,245,'NETWORK DIAGNOSTICS — F10 / F11',['Client: smoothed echo RTT, snapshot age','Host: latest peer packet age, input gaps','Sequence gaps are not exact packet loss','CSV: role, ages, RTT, gaps, recovery count','No client prediction or Internet relay','Trusted private IPv4 LAN only'])
text(30,630,'Acceptance: numerical simulations and localhost UDP; real SDL and physical multi-PC driving pending.',15,color='#56676e');svg.append('</g></svg>')
p=root/'docs/images/diagrams/lan_completion_0127.svg';p.write_text(''.join(svg));
try:
    import cairosvg
    cairosvg.svg2png(url=str(p),write_to=str(root/'docs/images/previews/lan_completion_0127.png'))
except ImportError:print('SVG generated; optional CairoSVG not installed')
