"""Generate the v0.12.2 session control diagram without changing historical images."""
from pathlib import Path
from xml.sax.saxutils import escape
ROOT=Path(__file__).resolve().parents[1]
parts=['<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="760" viewBox="0 0 1200 760"><rect width="1200" height="760" fill="#f2f5f4"/><defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10Z" fill="#587782"/></marker></defs>']
def rect(x,y,w,h,fill='#fff',stroke='#c3d0d2'):parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>')
def text(x,y,t,size=18,fill='#233c47',bold=False,anchor='start'):parts.append(f'<text x="{x}" y="{y}" font-family="sans-serif" font-size="{size}" font-weight="{"bold" if bold else "normal"}" fill="{fill}" text-anchor="{anchor}">{escape(t)}</text>')
def arrow(path):parts.append(f'<path d="{path}" fill="none" stroke="#587782" stroke-width="2.3" marker-end="url(#arrow)"/>')
text(35,48,'LAN session control — v0.12.2',30,bold=True);text(35,78,'One authoritative world • local replay viewer • connected clients stay in the live world',17,'#57727d')
rect(35,105,1130,380,'#e6eeeb');text(55,140,'HOST / PLAYER 1',22,bold=True)
for x,name,desc,fill in [(65,'LIVE','60 Hz physics + history','#4c7d75'),(445,'PAUSED','Frozen tick and car states','#657b89'),(825,'REPLAY','Read-only recent 15 s','#9a7845')]:
    rect(x,195,310,105,fill,fill);text(x+155,235,name,24,'#fff',True,'middle');text(x+155,267,desc,17,'#fff',False,'middle')
arrow('M375 214 H445');arrow('M445 280 H375');text(410,184,'F5',16,bold=True,anchor='middle')
arrow('M755 214 H825');arrow('M825 280 H755');text(790,184,'I',16,bold=True,anchor='middle')
text(600,332,'I can start from LIVE or PAUSED; exiting restores the previous phase.',18,'#365b66',True,'middle')
rect(65,355,520,96);text(85,384,'R — archive and reset',20,bold=True);text(85,411,'Reset all cars, time and scores; keep slots and sockets.',16);text(85,435,'Hold PAUSED until host F5.',16)
rect(615,355,520,96);text(635,384,'P — save shared archive',20,bold=True);text(635,411,'Last five minutes; instant replay does not change it.',16);text(635,435,'Tab cycles focus in instant and offline playback.',16)
arrow('M600 485 V534');text(630,514,'UDP snapshots + heartbeats remain active',16,'#365b66',True)
rect(35,535,1130,185);text(55,568,'CLIENTS / PLAYERS 2–4',22,bold=True)
for i in range(3):
    x=55+i*370;rect(x,589,350,87,'#e8eef0');text(x+16,617,f'P{i+2} • own camera and car',18,bold=True);text(x+16,643,'Frozen live scene during host replay',15);text(x+16,663,'Resume without reconnecting',15)
text(600,704,'Monotonic snapshot serial + epoch • clear interpolation on phase changes • discard stale commands',16,'#57727d',False,'middle')
svg=ROOT/'docs/images/diagrams/lan_session_control_0122.svg';svg.write_text(''.join(parts)+'</svg>')
try:
    import cairosvg
    cairosvg.svg2png(url=str(svg),write_to=str(ROOT/'docs/images/previews/lan_session_control_0122.png'))
except ImportError: print('Optional CairoSVG not installed; SVG generated')
