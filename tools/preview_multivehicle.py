"""Generate original architecture and LAN concept SVG (PNG via optional CairoSVG)."""
from pathlib import Path
from xml.sax.saxutils import escape
ROOT=Path(__file__).resolve().parents[1]
parts=['<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="780" viewBox="0 0 1200 780"><rect width="1200" height="780" fill="#f2f5f4"/>']
def text(x,y,s,size=20,color='#233c47',weight='normal',anchor='start'):
    parts.append(f'<text x="{x}" y="{y}" font-family="sans-serif" font-size="{size}" fill="{color}" font-weight="{weight}" text-anchor="{anchor}">{escape(s)}</text>')
def rect(x,y,w,h,fill,stroke='#c3d1d1',r=12):
    parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>')
def line(x1,y1,x2,y2,dash=False):
    parts.append(f'<path d="M{x1} {y1} L{x2} {y2}" stroke="#64878e" stroke-width="2" fill="none"'+(' stroke-dasharray="6 5"' if dash else '')+'/>')
text(38,47,'POLY RALLY 4x4 / MULTI-VEHICLE ARCHITECTURE',30,weight='bold');text(38,78,'v0.12.0  •  Implemented simulation foundation / planned LAN transport',17)
rect(35,103,1130,432,'#ffffff');text(57,135,'IMPLEMENTED — reusable full-player dynamics',21,weight='bold')
for i,(name,col) in enumerate(zip(('DUSTER','NIVA','GOLF II','YUGO'),('#dce4de','#9bae75','#87acc0','#d9b16d'))):
    x=58+i*282
    rect(x,153,238,92,'#e8efee');text(x+119,178,f'SLOT {i+1} / {name}',16,weight='bold',anchor='middle')
    rect(x+19,194,45,26,col,'#425760',5);rect(x+29,198,25,7,'#426779','#426779',2)
    text(x+75,203,'Own command + config',14);text(x+75,224,'Own pose, gears, assist',14)
    line(x+119,245,x+119,263)
    rect(x,263,238,49,'#4b7b7a','#4b7b7a');text(x+119,293,'step_vehicle() / 60 Hz',17,'#fff','bold','middle');line(x+119,312,x+119,331)
    line(x+119,331,600,331)
line(600,331,600,346);rect(155,346,890,64,'#375765','#375765');text(600,372,'VehicleSession: stable slot order • up to six pairs',20,'#fff','bold','middle');text(600,395,'Mass-weighted contact impulse, bounded separation, static obstacle recheck',16,'#dceae9',anchor='middle')
line(600,410,600,427);rect(210,427,780,56,'#e2ece8');text(600,450,'Immutable presentation snapshots + events',19,weight='bold',anchor='middle');text(600,472,'No SDL, sockets or record updates in the headless session',15,anchor='middle')
text(59,513,'Single-player main() now calls the same dynamics; legacy AI/race/recovery adapter remains in place.',15)
rect(35,552,1130,187,'#e5edef');text(57,585,'PLANNED — LAN Host / Join (v0.12.1+) ',21,weight='bold')
for i in range(4):
    x=62+i*280; rect(x,604,230,75,'#ffffff');text(x+115,630,'HOST / P1' if i==0 else f'CLIENT / P{i+1}',18,weight='bold',anchor='middle');text(x+115,655,'Local input + one camera',15,anchor='middle');line(x+115,679,x+115,700,True);line(x+115,700,600,700,True)
text(600,728,'Authoritative host • sequenced input/state • reliable session events • no network code yet',15,weight='bold',anchor='middle')
parts.append('</svg>');out=ROOT/'docs/images/diagrams/multi_vehicle_0120.svg';out.write_text(''.join(parts))
try:
    import cairosvg
    cairosvg.svg2png(url=str(out),write_to=str(ROOT/'docs/images/previews/multi_vehicle_0120.png'))
except ImportError: print('Optional CairoSVG unavailable; SVG generated.')
