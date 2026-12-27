#!/usr/bin/env python3
"""
world.py - Procedural rally, racing and stunt stages for Poly Rally 4x4.
Features:
  1. 4x4 Proving Ground Polygon (mud pit, steep 30% hill climb, articulation moguls,
     slalom gates, log bridge, corner chevrons & co-driver pacenotes)
  2. Žabljak & Durmitor Snow Pass (alpine hairpins, chalets, snow-dusted spruces)
  3. Fictional Adriatic Coastal GP and other Montenegrin-inspired stages
Includes TV Broadcast Camera Tripod placements along every stage for Stunts-style TV replays.
"""

import math
import random


def sample_catmull_rom(ctrl_pts: list[tuple[float, float, float]], samples_per_seg: int = 20, closed: bool = False):
    n = len(ctrl_pts)
    if n < 2:
        return list(ctrl_pts)
    out = []
    seg_count = n if closed else n - 1
    for i in range(seg_count):
        p0 = ctrl_pts[(i - 1) % n] if closed else ctrl_pts[max(0, i - 1)]
        p1 = ctrl_pts[i % n]
        p2 = ctrl_pts[(i + 1) % n] if closed else ctrl_pts[min(n - 1, i + 1)]
        p3 = ctrl_pts[(i + 2) % n] if closed else ctrl_pts[min(n - 1, i + 2)]
        for s in range(samples_per_seg):
            t = s / samples_per_seg
            t2 = t * t
            t3 = t2 * t
            pts = []
            for d in range(3):
                val = 0.5 * (
                    (2.0 * p1[d])
                    + (-p0[d] + p2[d]) * t
                    + (2.0 * p0[d] - 5.0 * p1[d] + 4.0 * p2[d] - p3[d]) * t2
                    + (-p0[d] + 3.0 * p1[d] - 3.0 * p2[d] + p3[d]) * t3
                )
                pts.append(round(val, 2))
            out.append(tuple(pts))
    if not closed:
        out.append(ctrl_pts[-1])
    return out


def _generate_tv_cameras(pts: list[tuple[float, float, float]], step: int = 22) -> list[tuple[float, float, float]]:
    """Places virtual TV broadcast tripods outside bends & hill crests."""
    cams = []
    for i in range(8, len(pts) - 2, step):
        x1, y1, z1 = pts[i]
        x2, y2, z2 = pts[min(len(pts) - 1, i + 1)]
        dx, dz = x2 - x1, z2 - z1
        L = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / L, dx / L
        side = 1.0 if (i // step) % 2 == 0 else -1.0
        cams.append((x1 + nx * side * 14.0, y1 + 4.8, z1 + nz * side * 14.0))
    return cams


def _build_polygon_stage() -> dict:
    """Eastnor/Millbrook-inspired 4x4 Training Polygon with distinct surface zones & obstacles."""
    ctrl = [
        (0.0, 0.0, 0.0),          # Start Gate & Briefing Barn
        (0.0, 0.0, 165.0),        # Slalom Gate Straight
        (45.0, -0.8, 310.0),      # Deep Mud Pit Basin
        (210.0, 1.5, 335.0),      # Sharp 90-deg Right onto Log Bridge
        (360.0, 16.5, 310.0),     # Steep 4x4 Hill Climb Crest
        (385.0, 6.0, 130.0),      # Sharp 90-deg Right into Articulation Moguls
        (365.0, 2.5, -45.0),      # Hairpin Entry
        (205.0, 1.0, -105.0),     # Tight 150-deg Gravel Hairpin
        (45.0, 0.2, -95.0),       # Final Chicane back to Start
    ]
    pts = sample_catmull_rom(ctrl, samples_per_seg=22, closed=True)

    # Surface overrides by segment index along the polygon loop
    n = len(pts)
    seg_surfaces = []
    for i in range(n):
        frac = i / n
        if 0.17 <= frac <= 0.30:
            seg_surfaces.append("mud")
        elif 0.38 <= frac <= 0.65:
            seg_surfaces.append("gravel")
        else:
            seg_surfaces.append("gravel" if frac > 0.72 else "asphalt")

    # Co-driver pacenotes along the stage
    pacenotes = [
        (pts[14], "SLALOM GATES", (255, 215, 70)),
        (pts[36], "DEEP MUD PIT! 4WD LOCK", (230, 130, 65)),
        (pts[64], "LOG BRIDGE", (200, 175, 110)),
        (pts[84], "STEEP HILL CLIMB! LOW GEAR", (255, 110, 75)),
        (pts[112], "ARTICULATION MOGULS", (255, 200, 70)),
        (pts[145], "RIGHT 3 GRAVEL", (140, 220, 255)),
        (pts[172], "HAIRPIN TO FINISH", (100, 255, 145)),
    ]

    rng = random.Random(707)
    scenery = [
        {"type": "barn", "x": -22.0, "y": 0.0, "z": 22.0, "w": 18.0, "d": 12.0, "h": 7.5},
        {"type": "barn", "x": 420.0, "y": 14.0, "z": 390.0, "w": 14.0, "d": 10.0, "h": 6.5},
    ]

    half_w = 5.2
    for i in range(0, len(pts), 3):
        x1, y1, z1 = pts[i]
        x2, y2, z2 = pts[(i + 1) % len(pts)]
        dx, dz = x2 - x1, z2 - z1
        L = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / L, dx / L

        # Slalom & obstacle gates
        if i in (12, 20, 28, 42, 66, 90, 120, 160):
            scenery.append({
                "type": "gate",
                "x1": x1 - nx * (half_w + 0.6), "z1": z1 - nz * (half_w + 0.6),
                "x2": x1 + nx * (half_w + 0.6), "z2": z1 + nz * (half_w + 0.6),
                "y": y1,
            })

        # Corner chevrons on sharp turns
        if i % 6 == 0:
            for side in (-1.0, 1.0):
                scenery.append({
                    "type": "chevron",
                    "x": x1 + nx * side * (half_w + 1.4),
                    "y": y1,
                    "z": z1 + nz * side * (half_w + 1.4),
                })

        for side in (-1.0, 1.0):
            off = half_w + rng.uniform(5.5, 18.0)
            scenery.append({
                "type": "spruce",
                "x": x1 + nx * side * off,
                "y": y1,
                "z": z1 + nz * side * off,
                "h": rng.uniform(5.5, 10.5),
                "r": rng.uniform(1.8, 3.0),
            })

    routes = [
        {
            "name": "Polygon Lap: Full 4x4 Proving Ground (Mud, Hill Climb, Moguls)",
            "start": pts[0],
            "goal": pts[-4],
            "goal_label": "POLYGON FINISH GATE",
            "radius": 16.0,
            "medals": (62.0, 74.0, 90.0),
            "splits": [pts[len(pts)//3], pts[(2*len(pts))//3]],
        },
        {
            "name": "Hill Climb Sprint: Start -> 4x4 Summit Crest",
            "start": pts[0],
            "goal": pts[92],
            "goal_label": "SUMMIT CREST",
            "radius": 16.0,
            "medals": (34.0, 42.0, 52.0),
            "splits": [pts[45]],
        },
    ]

    return {
        "id": "polygon",
        "title": "4x4 PROVING GROUND POLYGON",
        "default_surface": "gravel",
        "sea_side": None,
        "mountain_scale": 1.35,
        "mogul_zone": (106, 130),
        "roads": [{"name": "4x4 Training Loop", "width": 10.4, "loop": True, "points": pts, "seg_surfaces": seg_surfaces}],
        "scenery": scenery,
        "pacenotes": pacenotes,
        "tv_cams": _generate_tv_cameras(pts, step=20),
        "routes": routes,
    }


def _build_zabljak_stage() -> dict:
    """Žabljak & Durmitor Snow Rally Pass."""
    # Alternating climb, crest and descent; broad approaches to tighter switchbacks.
    ctrl = [
        (0., 0., 0.), (10., 15., 218.5), (18., 42., 414.),
        (70., 52., 500.25), (118., 61., 419.75), (100., 50., 184.),
        (155., 64., 115.), (215., 82., 189.75), (215., 113., 391.),
        (280., 108., 454.25), (470., 150., 310.5),
    ]
    pts = sample_catmull_rom(ctrl, samples_per_seg=22, closed=False)
    # A cleared, straight crest approach followed by a gradual transition to
    # the existing alpine climb. The rest of the switchbacks stay in place.
    for i,(x,y,z) in enumerate(pts):
        if z<=120 and i<20: pts[i]=(0.,0.,z)
        elif z<225 and i<24:
            t=(z-120)/105; t=t*t*(3-2*t)
            pts[i]=(round(x*t,2),round(y*t,2),z)
    rng = random.Random(202)
    scenery = []
    half_w = 4.9
    for i in range(0, len(pts) - 1, 3):
        x1, y1, z1 = pts[i]
        x2, y2, z2 = pts[i + 1]
        dx, dz = x2 - x1, z2 - z1
        L = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / L, dx / L
        if i % 36 == 0 and i > 0:
            scenery.append({
                "type": "gate",
                "x1": x1 - nx * (half_w + 0.8), "z1": z1 - nz * (half_w + 0.8),
                "x2": x1 + nx * (half_w + 0.8), "z2": z1 + nz * (half_w + 0.8),
                "y": y1,
            })
        for side in (-1.0, 1.0):
            if i % 12 == 0 and (i<45 or 105<i<150):
                scenery.append({
                    "type": "chalet",
                    "x": x1 + nx * side * (half_w + 15.0), "y": y1, "z": z1 + nz * side * (half_w + 15.0),
                    "w": rng.uniform(10.0, 14.0), "d": rng.uniform(9.0, 13.0), "h": rng.uniform(7.5, 11.0),
                })
            else:
                # Open summit and exposed approach contrast with the forest.
                if i>=170 and i%9: continue
                off = half_w + rng.uniform(7., 22.0)
                scenery.append({
                    "type": "spruce",
                    "x": x1 + nx * side * off, "y": y1, "z": z1 + nz * side * off,
                    "h": rng.uniform(6.5, 13.0), "r": rng.uniform(2.0, 3.4),
                })

    # Snow banks, exposed rock faces and village clusters, clear roadside silhouettes.
    for i in range(10,len(pts)-5,14):
        x,y,z=pts[i]; xx,_,zz=pts[i+1]; length=math.hypot(xx-x,zz-z) or 1.
        nx,nz=-(zz-z)/length,(xx-x)/length
        side=(-1)**(i//14)
        scenery.append(dict(type='rock',x=x+nx*side*11,z=z+nz*side*11,y=y,h=rng.uniform(2.5,5.5),r=rng.uniform(2.,3.5)))
        for sign in (-1,1):
            scenery.append(dict(type='marker',x=x+nx*sign*5.8,z=z+nz*sign*5.8,y=y,h=1.2))
    for i in (18,118,185):
        x,y,z=pts[i]
        for j in range(3): scenery.append(dict(type='chalet',x=x+25+j*15,z=z-18,y=y,w=10,d=9,h=6.5))

    pacenotes = [
        (pts[22], "SNOW CLIMB! EASY THROTTLE", (140, 225, 255)),
        (pts[58], "HAIRPIN RIGHT / BRAKE EARLY", (255, 110, 85)),
        (pts[126], "HAIRPIN LEFT / BRAKE EARLY", (255, 110, 85)),
        (pts[195], "SEDLO SUMMIT AHEAD", (100, 255, 150)),
    ]

    return {
        "id": "mountain",
        "route_revision": "0118",
        "title": "ŽABLJAK & DURMITOR SNOW PASS II",
        "default_surface": "snow",
        "sea_side": None,
        "mountain_scale": 2.3,
        "mogul_zone": None,
        "roads": [{"name": "Durmitor Alpine Pass", "width": 9.8, "loop": False, "points": pts, "seg_surfaces": ["snow"] * len(pts)}],
        "scenery": scenery,
        "pacenotes": pacenotes,
        "tv_cams": _generate_tv_cameras(pts, step=24),
        "routes": [
            {
                "name": "Durmitor Alpine Switchbacks II",
                "start": pts[0],
                "goal": pts[-1],
                "goal_label": "SEDLO SUMMIT",
                "radius": 18.0,
                "medals": (75., 105., 145.),
                "splits": [pts[len(pts)//3], pts[2*len(pts)//3]],
            }
        ],
    }


def _build_stunts_arena_stage() -> dict:
    """Classic Stunts (1990) inspired 4x4 Stunt Arena with a Jump Ramp & Vertical Loop-the-Loop."""
    ctrl = [
        (0.0, 0.0, 0.0),          # Start Straight
        (0.0, 0.0, 100.0),
        (0.0, 0.0, 220.0),        # High-speed approach to Jump Ramp (z=160..200)
        (0.0, 0.0, 440.0),
        (0.0, 0.0, 550.0),        # Approach to Vertical Loop (z=380)
        (0.0, 0.0, 620.0),        # Loop exit straight
        (160.0, 0.0, 720.0),      # Wide banked sweeper
        (320.0, 2.0, 560.0),      # Backstretch mud/gravel
        (320.0, 0.0, 220.0),      # Slalom return
        (180.0, 0.0, -100.0),     # Final bend
        (0.0, 0.0, -85.0),        # Straight alignment at the start
    ]
    pts = sample_catmull_rom(ctrl, samples_per_seg=22, closed=True)

    # Stunt features: Jump Ramp and Vertical Loop-the-Loop
    ramps = [
        {
            "x": 0.0, "z_start": 145.0, "z_end": 175.0,
            "width": 10.5, "height": 4.8, "y_base": 0.0,
        }
    ]
    loops = [
        {
            "x": 0.0, "z": 390.0, "y_base": 0.0,
            "radius": 14.0, "width": 9.0, "min_kmh": 65.0,
        }
    ]

    pacenotes = [
        ((0.0, 0.0, 115.0), "JUMP RAMP AHEAD! FULL THROTTLE", (255, 215, 65)),
        ((0.0, 0.0, 340.0), "LOOP LEFT ENTRY / 65+ KM/H", (255, 95, 75)),
        ((160.0, 0.0, 720.0), "WIDE SWEEPER RIGHT", (140, 220, 255)),
    ]

    scenery = [
        {"type": "barn", "x": -26.0, "y": 0.0, "z": 35.0, "w": 18.0, "d": 12.0, "h": 7.5},
        {"type": "gate", "x1": -6.0, "z1": 40.0, "x2": 6.0, "z2": 40.0, "y": 0.0},
    ]
    rng = random.Random(909)
    half_w = 5.5
    for i in range(0, len(pts), 4):
        x1, y1, z1 = pts[i]
        x2, y2, z2 = pts[(i + 1) % len(pts)]
        dx, dz = x2 - x1, z2 - z1
        L = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / L, dx / L
        for side in (-1.0, 1.0):
            off = half_w + rng.uniform(7.0, 18.0)
            scenery.append({
                "type": "spruce",
                "x": x1 + nx * side * off, "y": y1, "z": z1 + nz * side * off,
                "h": rng.uniform(5.5, 9.5), "r": rng.uniform(1.8, 2.8),
            })

    tv_cams = [
        (16.0, 5.5, 175.0),   # Trackside right at the Jump Ramp!
        (22.0, 12.0, 390.0),  # Trackside right beside the Vertical Loop!
    ] + _generate_tv_cameras(pts, step=24)

    return {
        "id": "stunts_arena",
        "title": "STUNTS 4x4 ARENA (JUMP & LOOP)",
        "default_surface": "asphalt",
        "sea_side": None,
        "mountain_scale": 1.1,
        "mogul_zone": None,
        "ramps": ramps,
        "loops": loops,
        "roads": [{"name": "Stunts 4x4 Arena", "width": 11.0, "loop": True, "points": pts, "seg_surfaces": ["asphalt"] * len(pts)}],
        "scenery": scenery,
        "pacenotes": pacenotes,
        "tv_cams": tv_cams,
        "routes": [
            {
                "name": "Stunt Run: Jump Ramp -> Vertical Loop -> Arena Lap",
                "start": pts[0],
                "goal": pts[-4],
                "goal_label": "ARENA FINISH",
                "radius": 16.0,
                "splits": [pts[len(pts)//3], pts[2*len(pts)//3]],
            }
        ],
    }


def _road(name, ctrl, width, surface, closed=False, samples=12):
    pts=sample_catmull_rom(ctrl,samples,closed)
    return dict(name=name,width=width,loop=closed,points=pts,seg_surfaces=[surface]*len(pts))


def _race_circuit():
    """Fast single-route speedway, with memorable landmarks and gentle sweepers."""
    from race import circuit_gates, gate_at
    from scenery import tunnel, bridge, grandstand
    st=_build_stunts_arena_stage()
    st.update(id='stunt_circuit', route_revision='0125', title='PODGORICA STUNT SPEEDWAY III', terrain_amp=3., offroad_surface='gravel', banked_road=True, mountain_corridor=True)
    ctrl=[(0,0,0),(0,0,100),(0,0,220),(0,0,440),(0,0,550),(0,0,620),
          (105,1,710),(155,1,730),(215,1,690),(270,1,710),(390,0,620),(410,0,490),(410,0,310),
          (410,0,130),(400,0,0),(355,0,-100),(280,5,-135),(200,5,-135),
          (120,5,-135),(45,0,-115),(0,0,-85)]
    road=_road('Stunt Speedway',ctrl,13.,'asphalt',True,16); st['roads']=[road]; pts=road['points']
    from banking import profile
    road['banks']=profile(len(pts),[(5*16,7*16,-25),(14*16,16*16,-25)])
    for i,(x,y,z) in enumerate(pts):
        if x>385 and 535<z<590: road['seg_surfaces'][i]='mud'
        elif x>385 and 35<z<80: road['seg_surfaces'][i]='gravel'
    st['ramps']=[dict(x=0.,z_start=145.,z_end=185.,width=13.,height=4.0,y_base=0.),
                 dict(x=410.9,z_start=475.,z_end=515.,width=13.6,height=3.5,y_base=0.,yaw=math.pi),
                 dict(x=410.7,z_start=210.,z_end=232.,width=13.6,height=.85,y_base=0.,yaw=math.pi),
                 dict(x=410.,z_start=140.,z_end=162.,width=13.6,height=.75,y_base=0.,yaw=math.pi)]
    st['loops']=[dict(x=0.,z=390.,y_base=0.,radius=13.,width=13.4,min_kmh=65.),
                 dict(x=410.2,z=285.,y_base=0.,radius=11.,width=13.4,min_kmh=62.,yaw=math.pi)]
    # Channel lowers the terrain, while the road remains the bridge's driveable deck.
    st['bridge_channel']=(200.,-135.,28.,90.)
    from stunts import stunt_local
    def stunt_gate_clear(p):
        x,_,z=p
        for r in st['ramps']:
            a,b=stunt_local(r,x,z)
            if abs(a-r['x'])<r['width']/2+3 and r['z_start']-12<b<r['z_end']+35: return False
        for l in st['loops']:
            a,b=stunt_local(l,x,z)
            if abs(a-l['x'])<l['width']/2+3 and abs(b-l['z'])<l['radius']+25: return False
        return True
    ids=circuit_gates(road,spacing=85,allowed=stunt_gate_clear); finish=len(pts)-4
    route=st['routes'][0]; route.update(name='Podgorica Stunt Speedway III',start=pts[0],goal=pts[finish],goal_label='SPEEDWAY FINISH',splits=[pts[i] for i in ids], gates=[gate_at(road,i) for i in ids],finish_gate=gate_at(road,finish),strict=True,required_jump=True,required_loop=True,medals=(78.,96.,120.))
    st['scenery']=[]
    rng=random.Random(908)
    for i in range(0,len(pts),8):
        x,y,z=pts[i]; _,_,dx,dz,_=gate_at(road,i)
        for sign in (-1,1):
            px,pz=x+sign*dz*22,z-sign*dx*22
            if abs(px)<42 and 10<pz<610 or abs(px-200)<45 and abs(pz+135)<95: continue
            st['scenery'].append(dict(type='spruce',x=px,z=pz,y=y,h=rng.uniform(6,10),r=2.6))
    for i in [0,*ids,finish]:
        x,y,z=pts[i]; gx,gz,dx,dz,_=gate_at(road,i)
        if abs(road['banks'][i])>.01 or abs(x)<8 and 475<z<555: continue # no overhead gate inside tunnel
        st['scenery'].append(dict(type='gate',x1=x-dz*7.4,z1=z+dx*7.4,x2=x+dz*7.4,z2=z-dx*7.4,y=y))
    for i in range(0,len(pts),4):
        x,y,z=pts[i]; _,_,dx,dz,_=gate_at(road,i)
        if abs(road['banks'][i])>.01: continue
        for side in (-1,1): st['scenery'].append(dict(type='marker',x=x+side*dz*7.4,z=z-side*dx*7.4,y=y,h=.8))
    # Structures have a small fixed polygon budget. The road itself supplies deck contact.
    st['scenery'] += [grandstand(16,65,0),tunnel(0,510,0,14.5,62),bridge(200,-135,5,66,13.)]
    st['scenery'] += [dict(type='barn',x=-24,z=66,y=0,w=15,d=25,h=6), grandstand(24,110,0,80), dict(type='barn',x=33,z=35,y=0,w=10,d=11,h=13)]
    # Tunnel contact rails outside the traffic corridor, never across the opening.
    st['extra_solids']=[(side*8.25,z,.95,0.,6.) for side in (-1,1) for z in range(480,542,3)]
    st['pacenotes']=[((0,0,115),'BIG JUMP / STRAIGHT APPROACH',(255,215,65)),((0,0,340),'LOOP LEFT ENTRY / 65+ KM/H',(255,190,75)),((0,0,460),'TUNNEL AHEAD',(140,220,255)),((0,0,585),'BANKED TURN / FOLLOW THE ROAD',(140,220,255)),((155,1,730),'CHICANE / BRAKE EARLY',(255,190,90)),((410,0,600),'MUD AHEAD / REDUCE SPEED',(255,190,90)),((411,0,515),'BIG JUMP B / STRAIGHT APPROACH',(255,215,65)),((410,0,335),'LOOP B / LEFT ENTRY / 62+ KM/H',(255,190,75)),((410,0,240),'RHYTHM RAMPS / CONTROL SPEED',(255,215,65)),((410,0,95),'GRAVEL / BRAKE FOR BEND',(255,210,90)),((400,0,15),'BANKED TURN / FAST RIGHT',(140,220,255)),((300,4,-132),'BRIDGE / STAY ON ROAD',(140,220,255))]
    st['tv_cams']=[(18,6,175),(25,11,390),(18,8,550),(435,9,410),(435,12,285),(435,7,175),(235,12,-155)]+_generate_tv_cameras(pts,step=24)
    xs=[p[0] for p in pts]; zs=[p[2] for p in pts]; mx=(min(xs)+max(xs))/2; mz=(min(zs)+max(zs))/2
    st['_map_overview']=(mx,mz,69/max(math.hypot(x-mx,z-mz) for x,_,z in pts))
    return st


def _expand_arena(stage):
    """Stunt Park III: one continuous lap, no connectors or crossing roads."""
    from race import circuit_gates, gate_at
    from scenery import grandstand
    stage.update(title="PODGORICA STUNT PARK III",route_revision='0125',terrain_amp=2.,offroad_surface='gravel')
    ctrl=[(0,0,0),(0,0,100),(0,0,220),(0,0,440),(0,0,550),(0,0,620),
          (85,0,705),(235,0,705),(320,0,620),(320,0,550),(320,0,440),
          (320,0,300),(320,0,140),(320,0,0),(250,0,-110),(75,0,-110),(0,0,-75)]
    road=_road('Stunt Park continuous circuit',ctrl,15.,'asphalt',True,16); pts=road['points']; stage['roads']=[road]
    for i,(x,y,z) in enumerate(pts):
        if 6*16<=i<8*16 or 14*16<=i<16*16: road['seg_surfaces'][i]='gravel'
    stage['ramps']=[dict(x=0.,z_start=145.,z_end=175.,width=14.5,height=3.8,y_base=0.),
                    dict(x=320.,z_start=470.,z_end=500.,width=14.5,height=2.6,y_base=0.,yaw=math.pi),
                    dict(x=320.,z_start=145.,z_end=170.,width=14.5,height=1.1,y_base=0.,yaw=math.pi)]
    stage['loops']=[dict(x=0.,z=390.,y_base=0.,radius=13.,width=14.,min_kmh=65.),
                    dict(x=320.,z=300.,y_base=0.,radius=11.,width=14.,min_kmh=62.,yaw=math.pi)]
    stage['mud_zones']=[(65,260,20),(255,380,22)] # optional off-road practice; no connecting paths
    stage['scenery']=[grandstand(20,65,0,65),dict(type='barn',x=-25,z=65,y=0,w=14,d=22,h=7)]
    rng=random.Random(125)
    for i in range(0,len(pts),6):
        x,y,z=pts[i]; _,_,dx,dz,_=gate_at(road,i)
        stage['scenery'].append(dict(type='marker',x=x-dz*8.6,z=z+dx*8.6,y=0,h=.8))
        if i%12==0: stage['scenery'].append(dict(type='spruce',x=x-dz*25,z=z+dx*25,y=0,h=rng.uniform(6,9),r=2.4))
    stage['scenery'].append(dict(type='gate',x1=-8.5,z1=40,x2=8.5,z2=40,y=0))
    stage['pacenotes']=[((0,0,110),'JUMP / STRAIGHT APPROACH',(255,215,65)),((0,0,340),'LOOP LEFT ENTRY / 65+ KM/H',(255,190,75)),((85,0,690),'GRAVEL SWEEPER / DRIFT',(255,210,90)),((320,0,535),'RETURN JUMP',(255,215,65)),((320,0,350),'LOOP LEFT ENTRY / 62+ KM/H',(255,190,75)),((320,0,200),'LOW RHYTHM RAMP',(255,215,65)),((280,0,-80),'GRAVEL SWEEPER / FOLLOW CIRCUIT',(255,210,90))]
    stage['tv_cams']=[(19,7,175),(24,12,390),(342,8,475),(342,12,300)]+_generate_tv_cameras(pts,step=24)
    from stunts import stunt_local
    def clear(p):
        x,_,z=p
        for r in stage['ramps']:
            a,b=stunt_local(r,x,z)
            if abs(a-r['x'])<r['width']/2+3 and r['z_start']-12<b<r['z_end']+35:return False
        for l in stage['loops']:
            a,b=stunt_local(l,x,z)
            if abs(a-l['x'])<l['width']/2+3 and abs(b-l['z'])<l['radius']+25:return False
        return True
    ids=circuit_gates(road,spacing=100,allowed=clear); finish=len(pts)-4
    stage['routes']=[dict(name='Stunt Park III Free Drive',start=pts[0],yaw=0.,goal=pts[0],goal_label='FREE DRIVE',radius=12,splits=[],free=True),
        dict(name='Stunt Park III Stunt Lap',start=pts[0],goal=pts[finish],goal_label='PARK FINISH',radius=15,splits=[pts[i] for i in ids],gates=[gate_at(road,i) for i in ids],finish_gate=gate_at(road,finish),strict=True,required_jump=True,required_loop=True)]
    xs=[p[0] for p in pts]; zs=[p[2] for p in pts]; mx=(min(xs)+max(xs))/2; mz=(min(zs)+max(zs))/2
    stage['_map_overview']=(mx,mz,69/max(1.,max(math.hypot(x-mx,z-mz) for x,_,z in pts)))
    return stage


def _local_stage(id,title,ctrl,surface,amp,grade,style):
    road=_road(title,ctrl,9.0,surface,samples=16); pts=road['points']; scenery=[]
    rng=random.Random(906 if id=='lovcen' else 907)
    for i in range(4,len(pts)-2,4):
        x,y,z=pts[i]; xx,_,zz=pts[i+1]; dx,dz=xx-x,zz-z; L=math.hypot(dx,dz) or 1
        for sign in (-1,1):
            d=rng.uniform(8,23); a,b=x-sign*dz/L*d,z+sign*dx/L*d
            if i%20==0 and i<85: scenery.append(dict(type='villa',x=a,y=y,z=b,w=7,d=9,h=5))
            elif i%8==0 or (id=='lovcen' and i>=95): scenery.append(dict(type='rock',x=a,y=y,z=b,r=rng.uniform(1.4,3),h=rng.uniform(1.4,4)))
            else: scenery.append(dict(type='spruce',x=a,y=y,z=b,r=2,h=rng.uniform(4,9)))
    return dict(id=id,title=title,default_surface=surface,terrain_amp=amp,terrain_x_grade=grade,mountain_scale=2.2 if id=='lovcen' else 1.1,sea_side=None,mogul_zone=None,roads=[road],scenery=scenery,pacenotes=[(pts[len(pts)//3],'TIGHT BENDS / BRAKE EARLY',(255,190,80)),(pts[2*len(pts)//3],'FINAL SECTOR',(120,240,160))],tv_cams=_generate_tv_cameras(pts,18),routes=[dict(name=title,start=pts[0],goal=pts[-1],goal_label='FINISH',radius=14,splits=[pts[len(pts)//3],pts[2*len(pts)//3]])])


def _moraca_stage():
    """Fictionalized canyon rally, authored in metres, not GIS data."""
    from race import gate_at
    from scenery import tunnel, bridge, roadside_rail, village_house
    # Keep tunnel portals and bridge approach fixed; add canyon-side climbs
    # and a more technical east-bank section without crossing the river again.
    ctrl=[(0,8,0),(0,8,170),(0,8,320),(0,8,490),(-20,25,650),
          (-110,60,830),(0,24,1040),(0,24,1220),(0,24,1380),(0,24,1540),
          (0,24,1700),(-65,46,1850),(0,24,2000),(70,24,2000),(130,24,2000),
          (190,24,2000),(260,24,2000),(360,55,2080),(400,86,2240),
          (325,70,2290),(285,96,2460),(400,115,2500),(430,93,2730),(380,133,2970)]
    road=_road('Moraca Canyon',ctrl,10.8,'asphalt',samples=12); pts=road['points']
    # Hold the first portal corridor level and centered. Blend into the climb
    # after the protected straight rather than letting the spline dip under it.
    for i,(x,y,z) in enumerate(pts[:41]):
        if i<=36: pts[i]=(0.,8.,z)
        else:
            t=(i-36)/4; t=t*t*(3-2*t)
            pts[i]=(x*t,8.+(y-8.)*t,z)

    st=dict(id='moraca',route_revision='0106',title='MORACA CANYON RALLY',default_surface='asphalt',offroad_surface='gravel',
            mountain_scale=2.65,terrain_amp=22.,river=(130.,12.,33.),sea_side=None,mogul_zone=None,
            roads=[road],scenery=[],pacenotes=[],tv_cams=_generate_tv_cameras(pts,step=19))
    sc=st['scenery']; rng=random.Random(999)
    for i in range(5,len(pts)-3,5):
        x,y,z=pts[i]; _,_,dx,dz,_=gate_at(road,i)
        if (abs(x)<7 and (235<z<405 or 1320<z<1500)) or (75<x<185 and abs(z-2000)<40): continue
        for side in (-1,1):
            off=13+rng.random()*7; px,pz=x+side*dz*off,z-side*dx*off
            sc.append(dict(type='rock' if i%10==0 else 'spruce',x=px,z=pz,y=y,h=rng.uniform(4,10),r=rng.uniform(2,4)))
        if i%10==0:
            side=1 if x<130 else -1
            sc.append(roadside_rail(x+side*dz*6.4,z-side*dx*6.4,y,math.atan2(dx,dz),12))
    # Straight portal sections; flat deck under each open-ended shell.
    sc.extend([tunnel(0,320,8,11.8,76),tunnel(0,1380,24,11.8,90),bridge(130,2000,24,92,10.8,26.)])
    for i in (4,12,232,245,258):
        x,y,z=pts[i]; _,_,dx,dz,_=gate_at(road,i)
        side=-1 if x<130 else 1; px,pz=x+side*dz*19,z-side*dx*19
        sc.append(village_house(px,pz,y))
    ids=list(range(12,len(pts)-5,12)); goal=len(pts)-1
    st['routes']=[dict(name='Moraca Canyon / Mountain Pass',start=pts[0],goal=pts[goal],goal_label='CANYON FINISH',radius=15,
        splits=[pts[i] for i in ids],gates=[gate_at(road,i) for i in ids],finish_gate=gate_at(road,goal),strict=True,medals=(125.,165.,210.))]
    for i in [0,*ids,goal]:
        x,y,z=pts[i]; _,_,dx,dz,_=gate_at(road,i)
        if (abs(x)<7 and (270<z<370 or 1320<z<1440)) or (75<x<185 and abs(z-2000)<20): continue
        sc.append(dict(type='gate',x1=x-dz*6.3,z1=z+dx*6.3,x2=x+dz*6.3,z2=z-dx*6.3,y=y))
    st['pacenotes']=[((0,8,235),'TUNNEL AHEAD',(255,210,85)),((0,24,1260),'SECOND TUNNEL',(255,210,85)),(pts[139],'DESCENT / BRIDGE TURN',(145,222,255)),(pts[201],'STEEP CLIMB / TIGHT BENDS',(255,210,90)),(pts[216],'DESCENT / BRAKE EARLY',(255,170,85)),(pts[-40],'VILLAGE / FINAL SECTOR',(255,210,90))]
    st['tv_cams']=[(20,13,260),(22,29,1425),(130,37,1978)]+st['tv_cams']
    xs=[p[0] for p in pts]; zs=[p[2] for p in pts]; mx=(min(xs)+max(xs))/2; mz=(min(zs)+max(zs))/2
    st['_map_overview']=(mx,mz,69/max(math.hypot(x-mx,z-mz) for x,_,z in pts))
    st['extra_solids']=[(side*6.5,z,.65,y,6.) for center,y,length in ((320,8,76),(1380,24,90)) for side in (-1,1) for z in range(center-length//2,center+length//2+1,4)]
    return st


def _polish_scenic(stage):
    from scenery import roadside_rail, village_house
    from race import gate_at
    road=stage['roads'][0]; pts=road['points']; sc=stage['scenery']
    if stage['id']=='mountain':
        # Wet cleared pavement on selected straight sectors, packed snow elsewhere.
        for i in range(len(pts)):
            if 8<=i<40 or 105<=i<124 or 187<=i<203: road['seg_surfaces'][i]='rain'
        stage['terrain_amp']=45.
        for i in range(8,len(pts)-4,12):
            x,y,z=pts[i]; _,_,dx,dz,_=gate_at(road,i)
            sc.append(roadside_rail(x+dz*6.5,z-dx*6.5,y,math.atan2(dx,dz),10))
        stage['pacenotes'] += [(pts[82],'DOWNHILL / BRAKE EARLY',(255,170,85)),(pts[135],'STEEP CLIMB / LOW GRIP',(255,210,90)),(pts[4],'CLEARED / WET ASPHALT AHEAD',(150,219,255)),(pts[36],'PACKED SNOW / LOW GRIP',(180,230,255))]

def _extreme_trail():
    """Dedicated slow trial, with authored ford bed and crossfall."""
    from race import gate_at
    ctrl=[(0,0,0),(0,0,55),(0,0,90),(0,-.65,105),(0,-.65,135),(0,0,150),
          (0,1,185),(35,1,235),(65,4,275),(75,23,340),(85,27,380),
          (140,27,410),(170,18,460),(165,18,505),(210,26,550),(235,40,605),
          (280,40,660),(300,38,705),(300,38,720)]
    road=_road('Extreme Trail',ctrl,6.4,'gravel',samples=12); pts=road['points']
    # Exactly linear ford banks and flat bed, preventing spline overshoot.
    for i in range(2*12,5*12+1):
        k=min(i//12,4); t=(i-k*12)/12
        a,b=ctrl[k],ctrl[k+1]; pts[i]=tuple(a[j]+(b[j]-a[j])*t for j in range(3))
    road['banks']=[0.]*len(pts)
    for i in range(len(pts)):
        if 2*12<=i<5*12: road['seg_surfaces'][i]='water'
        elif 6*12<=i<9*12 or 12*12<=i<14*12: road['seg_surfaces'][i]='mud'
        if 10*12<=i<=12*12: road['banks'][i]=.20*math.sin(math.pi*(i-10*12)/24)**2
    scenery=[]; rng=random.Random(107)
    for i in range(8,len(pts)-4,5):
        x,y,z=pts[i]; _,_,dx,dz,_=gate_at(road,i)
        for sign in (-1,1):
            d=rng.uniform(7,13); a,b=x+dz*d*sign,z-dx*d*sign
            if i%3==0: scenery.append(dict(type='rock',x=a,y=y,z=b,r=rng.uniform(1.,2.4),h=rng.uniform(.9,2.6)))
            else: scenery.append(dict(type='pine',x=a,y=y,z=b,r=2.,h=rng.uniform(4.,8.)))
    # Deliberate slalom rocks inside the driving corridor: staggered, leaving
    # at least 3 m of usable width on the opposite side.
    for k,sign in ((15*12+3,1),(15*12+8,-1),(16*12+3,1),(16*12+8,-1)):
        x,y,z=pts[k]; _,_,dx,dz,_=gate_at(road,k)
        scenery.append(dict(type='rock',x=x+dz*2.35*sign,y=y,z=z-dx*2.35*sign,r=.85,h=.75,trail_obstacle=True))
    indices=[2*12,42,5*12,7*12,9*12,11*12,13*12,15*12,17*12]
    finish=17*12+8
    route=dict(name='Extreme Trail II',start=pts[0],goal=pts[finish],goal_label='TRAIL FINISH',strict=True,
               splits=[pts[i] for i in indices],gates=[gate_at(road,i) for i in indices],finish_gate=gate_at(road,finish),medals=(210.,270.,360.))
    notes=[(0,'TRAIL / FAST CONNECTORS / L: LOW RANGE'),(2*12,'FORD / 0.65 M MAX / SLOW'),(6*12,'DEEP MUD / KEEP MOMENTUM'),(8*12,'STEEP CLIMB / FIRST GEAR'),(10*12,'SIDE SLOPE / STEADY STEERING'),(12*12,'MUD DESCENT / BRAKE EARLY'),(15*12,'ROCK SLALOM / PICK YOUR LINE')]
    return dict(id='extreme_trail',route_revision='0116',title='4x4 EXTREME TRAIL II',trail=True,
                trail_water=(0.,90.,150.,3.2,0.),default_surface='gravel',offroad_surface='mud',terrain_amp=13.,
                mountain_scale=1.4,sea_side=None,mogul_zone=None,roads=[road],scenery=scenery,
                pacenotes=[(pts[i],text,(255,210,95)) for i,text in notes],tv_cams=_generate_tv_cameras(pts,12),routes=[route],
                _map_overview=(150.,360.,.17))


def get_all_stages() -> list[dict]:
    from rally_redesign import rallycross, lake_rally
    from world_experience import adriatic_gp, add_landmarks
    stages = [
        _race_circuit(),
        _expand_arena(_build_stunts_arena_stage()),
        rallycross(),
        _build_zabljak_stage(),
        adriatic_gp(),
        _local_stage('lovcen','LOVCEN HILL CLIMB',[(0,0,0),(0,12,180),(65,22,250),(110,38,170),(90,55,30),(180,61,-5),(230,57,160),(310,71,230),(350,94,70),(440,119,30),(520,147,230),(650,170,300)],'asphalt',28,.27,'stone'),
        lake_rally(),
        _moraca_stage(),
        _extreme_trail(),
    ]

    from terrain import prepare_ground, prepare_surface_patches, validate_scenery, road_clearance, height_at
    for stage in stages:
        if stage['id']=='mountain': stage.update(terrain_amp=33.,terrain_x_grade=.13)
        elif stage['id']=='skadar': stage.setdefault('water_zone',(600,100,270,200))
        _polish_scenic(stage)
        from mountain_redesign import refine_mountain
        refine_mountain(stage)
        for road in stage['roads']:
            prepare_road(road)
        add_landmarks(stage)
        # Competitive main routes use ordered, directional gates, including
        # legacy single-road stages. Retain custom alternate/free-drive routes.
        if len(stage['roads'])==1 and not stage['routes'][0].get('strict') and not stage['routes'][0].get('free'):
            from race import gate_at
            road=stage['roads'][0]; pts=road['points']; route=stage['routes'][0]
            finish=pts.index(route['goal']); indices=[]; distance=0.
            for i in range(1,finish):
                distance+=math.hypot(pts[i][0]-pts[i-1][0],pts[i][2]-pts[i-1][2])
                if distance>=110 and i<finish-2: indices.append(i); distance=0.
            route.update(strict=True,splits=[pts[i] for i in indices],gates=[gate_at(road,i) for i in indices],finish_gate=gate_at(road,finish))
            xs=[v[0] for v in pts]; zs=[v[2] for v in pts]; mx=(min(xs)+max(xs))/2; mz=(min(zs)+max(zs))/2
            stage['_map_overview']=(mx,mz,69/max(1.,max(math.hypot(x-mx,z-mz) for x,_,z in pts)))
        from race import gate_at
        from scenery import fit_bridge
        stage['start_gate']=gate_at(stage['roads'][0],0)
        for prop in stage['scenery']:
            if 'bridge_spec' in prop: fit_bridge(prop,stage['roads'][0])
        if stage.get('route_revision') in ('0106','0118'):
            # Straight rail beams can cut across a tight spline bend. Reject
            # any rail whose vertices or face edge midpoints intrude on the road.
            kept=[]; rejected=[]
            for prop in stage['scenery']:
                if prop.get('roadside_rail'):
                    vertices=[(p[0],p[2]) for face,_ in prop['faces'] for p in face]
                    samples=[(a[0]+(b[0]-a[0])*t/8,a[2]+(b[2]-a[2])*t/8) for face,_ in prop['faces'] for a,b in zip(face,face[1:]+face[:1]) for t in range(1,8)]
                    if any(road_clearance(stage,x,z,.20,margin=.20)<0 for x,z in set(vertices+samples)):
                        rejected.append(prop); continue
                kept.append(prop)
            stage['scenery']=kept; stage['_rails_removed']=rejected
        if stage.get('route_revision')=='0117':
            from terrain import coast_water
            zone=stage.get('water_zone')
            def on_water(p):
                if 'x' not in p or 'z' not in p: return False
                x,z=p['x'],p['z']
                return coast_water(stage,x,z) or bool(zone and ((x-zone[0])/zone[2])**2+((z-zone[1])/zone[3])**2<1)
            stage['scenery']=[p for p in stage['scenery'] if not on_water(p)]
        validate_scenery(stage)
        prepare_ground(stage)
        if stage.get('mountain_corridor'):
            from mountain_world import prepare_corridor
            prepare_corridor(stage)
        from visual_design import turn_signs
        stage['scenery'].extend(turn_signs(stage))
        if stage.get('route_revision') in ('0106','0107','0117','0118','0125','0126'):
            stage['tv_cams']=[(x,max(y,height_at(stage,x,z)+2.5),z) for x,y,z in stage['tv_cams']]
        prepare_surface_patches(stage)
        if stage.get('trail'):
            from terrain import road_info
            for prop in stage['scenery']:
                if prop.get('trail_obstacle'): prop['y']=road_info(stage,prop['x'],prop['z'])[0]
        from stunts import ramp_faces, loop_faces, mesh_bound
        for rp in stage.get("ramps",[]):
            rp["faces"]=ramp_faces(rp); rp["bound"]=mesh_bound(rp["faces"])
        for lp in stage.get("loops",[]):
            lp["faces"]=loop_faces(lp); lp["faces_far"]=loop_faces(lp,16); lp["bound"]=mesh_bound(lp["faces"])
        stage['solids']=stage.get('extra_solids',[])+[v for p in stage['scenery'] for v in p.get('bridge_solids',[])]+[(p['x'],p['z'],p['r'],p['y'],p['h']) for p in stage['scenery'] if p['type'] in ('rock','cone')]
        # Building mesh and solid now use the same axis-aligned footprint.
        stage['box_solids']=[(p['x'],p['z'],p.get('w',4.5)/2,p.get('d',4.5)/2,p['y'],p['h']) for p in stage['scenery'] if p['type'] in ('barn','villa','chalet','apartment','campus_building','lighthouse')]
    return stages


def prepare_road(road):
    """Cache segment geometry and shared road-edge normals at load time."""
    pts=road['points']; n=len(pts); closed=road.get('loop',False)
    normals=[]; segments=[]
    for i in range(n if closed else n-1):
        x,y,z=pts[i]; xx,yy,zz=pts[(i+1)%n]
        dx,dz=xx-x,zz-z; l2=dx*dx+dz*dz; length=math.sqrt(l2) or 1.
        normals.append((-dz/length,dx/length))
        segments.append((x,y,z,dx,yy-y,dz,l2,math.atan2(yy-y,length)))
    edges=[]
    for i in range(n):
        a=normals[(i-1)%len(normals)] if closed or i>0 else normals[0]
        b=normals[i%len(normals)] if closed or i<n-1 else normals[-1]
        nx,nz=a[0]+b[0],a[1]+b[1]; mag=math.hypot(nx,nz)
        if mag<1e-6: nx,nz=b
        else: nx,nz=nx/mag,nz/mag
        scale=min(1.75,1./max(.57,nx*b[0]+nz*b[1]))*road['width']*.5
        edges.append((nx*scale,nz*scale))
    road['_segments']=segments; road['_edges']=edges
