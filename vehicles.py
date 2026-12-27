#!/usr/bin/env python3
"""
vehicles.py - Procedural, stylized 3D vehicle meshes for Poly Rally 4x4.
Each vehicle is built from clean, outward-wound convex quads/tris with material tags
('body', 'trim', 'glass', 'headlight', 'taillight', 'signal', 'spare', 'roof', 'grille')
so flat-shaded directional lighting + back-face culling + crisp vector edges make
every 4x4 instantly recognizable without spiderweb clutter.
"""

import math



def _round_lamp(cx, cy, cz, radius, mat="headlight", sides=10, forward=True):
    """Generates a true round 10-sided polygon lamp facing +Z (or -Z) with a dark bezel."""
    pts = []
    bezel = []
    for i in range(sides):
        a = (i / sides) * math.tau
        dx = math.cos(a) * radius
        dy = math.sin(a) * radius
        pts.append((cx + dx, cy + dy, cz + (0.02 if forward else -0.02)))
        bezel.append((cx + dx * 1.18, cy + dy * 1.18, cz + (0.005 if forward else -0.005)))
    if not forward:
        pts.reverse()
        bezel.reverse()
    return [(bezel, "trim"), (pts, mat)]


def _box_faces(x0, x1, y0, y1, z0, z1, mat="body", skip=()):
    """Helper to generate 6 outward-wound quad faces for an axis-aligned box.
    Coord system: +X right, +Y up, +Z forward.
    """
    verts = [
        (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),  # 0..3: back (z0)
        (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),  # 4..7: front (z1)
    ]
    # Outward winding (right-hand rule: (v1-v0)x(v2-v0) points outward)
    quads = {
        "back":   ([0, 3, 2, 1], mat),
        "front":  ([4, 5, 6, 7], mat),
        "left":   ([0, 4, 7, 3], mat),
        "right":  ([1, 2, 6, 5], mat),
        "top":    ([3, 7, 6, 2], mat),
        "bottom": ([0, 1, 5, 4], mat),
    }
    faces = []
    for side, (idxs, m) in quads.items():
        if side not in skip:
            faces.append(([verts[i] for i in idxs], m))
    return faces


def _prism_section(z0, z1, profile0, profile1, mat_sides="body", mat_top="body", cap_back=None, cap_front=None):
    """Lofts a cross-section from z0 to z1.
    profile is a list of (x, y) tuples ordered counter-clockwise when looking from +Z toward -Z
    (i.e. bottom-left -> bottom-right -> top-right -> top-left).
    """
    n = len(profile0)
    faces = []
    for i in range(n):
        j = (i + 1) % n
        p00 = (profile0[i][0], profile0[i][1], z0)
        p01 = (profile0[j][0], profile0[j][1], z0)
        p11 = (profile1[j][0], profile1[j][1], z1)
        p10 = (profile1[i][0], profile1[i][1], z1)
        # Outward normal for CCW profile in XY looking from +Z:
        # edge along profile is p01-p00, edge along +Z is p10-p00
        # (p01 - p00) x (p10 - p00) points outward
        m = mat_top if (i == 2 and n == 4) else mat_sides
        faces.append(([p00, p01, p11, p10], m))
    if cap_back is not None:
        # Back face normal is -Z -> clockwise in XY
        faces.append(([(x, y, z0) for (x, y) in reversed(profile0)], cap_back))
    if cap_front is not None:
        # Front face normal is +Z -> CCW in XY
        faces.append(([(x, y, z1) for (x, y) in profile1], cap_front))
    return faces


def _build_duster_mesh():
    """Dacia Duster II (4.34m L x 1.80m W x 1.69m H) — flared arches, skidplates, roof rails, Y-lights."""
    faces = []
    # Lower body tub (bumper to bumper)
    faces += _prism_section(
        -2.12, -1.75,
        [(-0.78, 0.36), (0.78, 0.36), (0.82, 1.02), (-0.82, 1.02)],
        [(-0.88, 0.32), (0.88, 0.32), (0.88, 1.04), (-0.88, 1.04)],
        mat_sides="body", mat_top="body", cap_back="body"
    )
    faces += _prism_section(
        -1.75, 1.05,
        [(-0.88, 0.32), (0.88, 0.32), (0.88, 1.04), (-0.88, 1.04)],
        [(-0.88, 0.32), (0.88, 0.32), (0.86, 0.98), (-0.86, 0.98)],
        mat_sides="body", mat_top="body"
    )
    # Sculpted Hood (1.05 -> 2.15)
    faces += _prism_section(
        1.05, 2.15,
        [(-0.88, 0.32), (0.88, 0.32), (0.86, 0.98), (-0.86, 0.98)],
        [(-0.78, 0.34), (0.78, 0.34), (0.76, 0.86), (-0.76, 0.86)],
        mat_sides="body", mat_top="body", cap_front="grille"
    )
    # Greenhouse / Cabin (raked windshield + slightly raked tailgate)
    faces += _prism_section(
        -1.95, -1.55,
        [(-0.80, 1.04), (0.80, 1.04), (0.68, 1.56), (-0.68, 1.56)],
        [(-0.82, 1.04), (0.82, 1.04), (0.68, 1.58), (-0.68, 1.58)],
        mat_sides="glass", mat_top="roof", cap_back="glass"
    )
    faces += _prism_section(
        -1.55, 0.25,
        [(-0.82, 1.04), (0.82, 1.04), (0.68, 1.58), (-0.68, 1.58)],
        [(-0.82, 0.98), (0.82, 0.98), (0.68, 1.58), (-0.68, 1.58)],
        mat_sides="glass", mat_top="roof"
    )
    faces += _prism_section(
        0.25, 1.02,
        [(-0.82, 0.98), (0.82, 0.98), (0.68, 1.58), (-0.68, 1.58)],
        [(-0.84, 0.98), (0.84, 0.98), (0.80, 1.00), (-0.80, 1.00)],
        mat_sides="glass", mat_top="glass", cap_front="glass"
    )
    # Flared Wheel Arches (4 signature Duster haunches)
    for sx in (-1, 1):
        x0, x1 = (0.86, 0.95) if sx > 0 else (-0.95, -0.86)
        faces += _box_faces(x0, x1, 0.34, 0.78, 0.95, 1.70, mat="trim", skip=("bottom",))
        faces += _box_faces(x0, x1, 0.34, 0.78, -1.70, -0.95, mat="trim", skip=("bottom",))
    # Front & Rear Skidplates
    faces += _box_faces(-0.55, 0.55, 0.28, 0.48, 2.13, 2.20, mat="trim")
    faces += _box_faces(-0.55, 0.55, 0.32, 0.50, -2.18, -2.11, mat="trim")
    # Longitudinal Roof Rails
    for sx in (-1, 1):
        rx0, rx1 = (0.58, 0.64) if sx > 0 else (-0.64, -0.58)
        faces += _box_faces(rx0, rx1, 1.58, 1.68, -1.48, 0.18, mat="trim")
    # Headlights & Taillights
    faces += _box_faces(-0.74, -0.44, 0.68, 0.84, 2.14, 2.18, mat="headlight")
    faces += _box_faces(0.44, 0.74, 0.68, 0.84, 2.14, 2.18, mat="headlight")
    faces += _box_faces(-0.78, -0.52, 0.78, 0.98, -2.15, -2.11, mat="taillight")
    faces += _box_faces(0.52, 0.78, 0.78, 0.98, -2.15, -2.11, mat="taillight")
    return faces


def _build_panda_mesh():
    """Fiat Panda 4x4 Mk1 (3.41m L x 1.49m W x 1.49m H) — crisp Giugiaro origami box, rubber cladding."""
    faces = []
    # Lower rubber cladding band (classic Panda 4x4 dark side molding)
    faces += _box_faces(-0.75, 0.75, 0.24, 0.56, -1.68, 1.68, mat="trim")
    # Upper metal body (flat sides, short hood)
    faces += _prism_section(
        -1.66, 0.82,
        [(-0.74, 0.56), (0.74, 0.56), (0.73, 0.94), (-0.73, 0.94)],
        [(-0.74, 0.56), (0.74, 0.56), (0.73, 0.92), (-0.73, 0.92)],
        mat_sides="body", mat_top="body", cap_back="body"
    )
    # Short flat hood (0.82 -> 1.68)
    faces += _prism_section(
        0.82, 1.68,
        [(-0.74, 0.56), (0.74, 0.56), (0.73, 0.92), (-0.73, 0.92)],
        [(-0.72, 0.54), (0.72, 0.54), (0.70, 0.82), (-0.70, 0.82)],
        mat_sides="body", mat_top="body", cap_front="grille"
    )
    # Flat-plane Giugiaro Cabin (very upright tailgate & windshield)
    faces += _prism_section(
        -1.62, -1.36,
        [(-0.72, 0.94), (0.72, 0.94), (0.64, 1.48), (-0.64, 1.48)],
        [(-0.72, 0.94), (0.72, 0.94), (0.64, 1.49), (-0.64, 1.49)],
        mat_sides="glass", mat_top="roof", cap_back="glass"
    )
    faces += _prism_section(
        -1.36, 0.34,
        [(-0.72, 0.94), (0.72, 0.94), (0.64, 1.49), (-0.64, 1.49)],
        [(-0.72, 0.92), (0.72, 0.92), (0.64, 1.49), (-0.64, 1.49)],
        mat_sides="glass", mat_top="roof"
    )
    faces += _prism_section(
        0.34, 0.84,
        [(-0.72, 0.92), (0.72, 0.92), (0.64, 1.49), (-0.64, 1.49)],
        [(-0.72, 0.92), (0.72, 0.92), (0.70, 0.94), (-0.70, 0.94)],
        mat_sides="glass", mat_top="glass", cap_front="glass"
    )
    # Chunky black front/rear bumpers
    faces += _box_faces(-0.76, 0.76, 0.24, 0.44, 1.66, 1.74, mat="trim")
    faces += _box_faces(-0.76, 0.76, 0.24, 0.44, -1.74, -1.66, mat="trim")
    # Classic rectangular Panda headlights + vertical taillights
    faces += _box_faces(-0.68, -0.36, 0.62, 0.80, 1.67, 1.71, mat="headlight")
    faces += _box_faces(0.36, 0.68, 0.62, 0.80, 1.67, 1.71, mat="headlight")
    faces += _box_faces(-0.70, -0.54, 0.58, 0.90, -1.70, -1.66, mat="taillight")
    faces += _box_faces(0.54, 0.70, 0.58, 0.90, -1.70, -1.66, mat="taillight")
    # Simple expedition roof basket
    faces += _box_faces(-0.56, 0.56, 1.49, 1.56, -1.20, 0.15, mat="trim")
    return faces


def _build_niva_mesh():
    """Lada Niva 1.7i (3.74m L x 1.68m W x 1.64m H) — high eyebrow signals, sloped hatch, chrome bars."""
    faces = []
    # Main body tub
    faces += _prism_section(
        -1.84, 0.85,
        [(-0.82, 0.34), (0.82, 0.34), (0.80, 1.00), (-0.80, 1.00)],
        [(-0.83, 0.34), (0.83, 0.34), (0.80, 0.98), (-0.80, 0.98)],
        mat_sides="body", mat_top="body", cap_back="body"
    )
    # Long flat Niva hood (0.85 -> 1.84)
    faces += _prism_section(
        0.85, 1.84,
        [(-0.83, 0.34), (0.83, 0.34), (0.80, 0.98), (-0.80, 0.98)],
        [(-0.80, 0.36), (0.80, 0.36), (0.78, 0.94), (-0.78, 0.94)],
        mat_sides="body", mat_top="body", cap_front="grille"
    )
    # Hood air intake scoop
    faces += _box_faces(-0.26, 0.26, 0.95, 1.01, 0.95, 1.32, mat="trim")
    # Signature steeply sloped fastback rear hatch (-1.82 -> -1.18)
    faces += _prism_section(
        -1.82, -1.18,
        [(-0.78, 1.00), (0.78, 1.00), (0.66, 1.62), (-0.66, 1.62)],
        [(-0.78, 1.00), (0.78, 1.00), (0.66, 1.63), (-0.66, 1.63)],
        mat_sides="glass", mat_top="roof", cap_back="glass"
    )
    faces += _prism_section(
        -1.18, 0.32,
        [(-0.78, 1.00), (0.78, 1.00), (0.66, 1.63), (-0.66, 1.63)],
        [(-0.78, 0.98), (0.78, 0.98), (0.66, 1.63), (-0.66, 1.63)],
        mat_sides="glass", mat_top="roof"
    )
    faces += _prism_section(
        0.32, 0.86,
        [(-0.78, 0.98), (0.78, 0.98), (0.66, 1.63), (-0.66, 1.63)],
        [(-0.78, 0.98), (0.78, 0.98), (0.74, 1.00), (-0.74, 1.00)],
        mat_sides="glass", mat_top="glass", cap_front="glass"
    )
    # Iconic aluminum/chrome protruding Niva bumpers
    faces += _box_faces(-0.82, 0.82, 0.38, 0.50, 1.84, 1.94, mat="trim")
    faces += _box_faces(-0.82, 0.82, 0.38, 0.50, -1.94, -1.84, mat="trim")
    # True Round 10-sided Headlights + signature turn-signal eyebrows mounted ABOVE headlights
    faces += _round_lamp(-0.57, 0.72, 1.84, 0.12, mat="headlight", sides=10, forward=True)
    faces += _round_lamp(0.57, 0.72, 1.84, 0.12, mat="headlight", sides=10, forward=True)
    faces += _box_faces(-0.72, -0.42, 0.86, 0.94, 1.83, 1.89, mat="signal")
    faces += _box_faces(0.42, 0.72, 0.86, 0.94, 1.83, 1.89, mat="signal")
    # High horizontal rear taillights
    faces += _box_faces(-0.76, -0.42, 0.76, 0.92, -1.87, -1.83, mat="taillight")
    faces += _box_faces(0.42, 0.76, 0.76, 0.92, -1.87, -1.83, mat="taillight")
    return faces


def _build_defender_mesh():
    """Land Rover Defender 90 (3.88m L x 1.79m W x 1.96m H) — tall slab sides, white alpine roof, rear spare."""
    faces = []
    # Slab-sided lower body (-1.88 -> 0.80)
    faces += _box_faces(-0.88, 0.88, 0.38, 1.14, -1.88, 0.80, mat="body")
    # Flat front wing fenders + recessed center grille
    faces += _box_faces(-0.88, -0.42, 0.38, 1.10, 0.80, 1.90, mat="body")
    faces += _box_faces(0.42, 0.88, 0.38, 1.10, 0.80, 1.90, mat="body")
    # Center bonnet (slightly raised) & recessed front grille
    faces += _box_faces(-0.42, 0.42, 0.40, 1.16, 0.80, 1.82, mat="body")
    faces += _box_faces(-0.42, 0.42, 0.46, 1.06, 1.80, 1.84, mat="grille")
    # Tall upright Defender cabin (-1.86 -> 0.56)
    faces += _box_faces(-0.82, 0.82, 1.14, 1.80, -1.86, 0.56, mat="glass")
    # Distinct white Safari / Alpine roof cap
    faces += _prism_section(
        -1.86, 0.56,
        [(-0.82, 1.80), (0.82, 1.80), (0.74, 1.96), (-0.74, 1.96)],
        [(-0.82, 1.80), (0.82, 1.80), (0.74, 1.96), (-0.74, 1.96)],
        mat_sides="roof", mat_top="roof", cap_back="roof", cap_front="roof"
    )
    # Heavy steel front bumper + expedition roof rack + snorkel
    faces += _box_faces(-0.92, 0.92, 0.36, 0.52, 1.88, 2.00, mat="trim")
    faces += _box_faces(-0.72, 0.72, 1.96, 2.05, -1.75, 0.35, mat="trim")
    faces += _box_faces(0.84, 0.94, 1.08, 1.94, 0.54, 0.64, mat="trim")  # Right A-pillar snorkel
    # Signature Rear-Mounted Spare Wheel on Tailgate
    faces += _box_faces(-0.36, 0.36, 0.66, 1.38, -2.16, -1.88, mat="spare")
    # True Round Defender headlights on outer wings + rear lights
    faces += _round_lamp(-0.65, 0.84, 1.90, 0.12, mat="headlight", sides=10, forward=True)
    faces += _round_lamp(0.65, 0.84, 1.90, 0.12, mat="headlight", sides=10, forward=True)
    faces += _box_faces(-0.84, -0.72, 0.56, 0.94, -1.91, -1.87, mat="taillight")
    faces += _box_faces(0.72, 0.84, 0.56, 0.94, -1.91, -1.87, mat="taillight")
    return faces


VEHICLES = {
    "duster": {
        "name": "Dacia Duster II 1.5 dCi 4x4",
        "short": "DUSTER 4x4",
        "mass": 1380.0,
        "power": 115.0,
        "max_kmh": 158.0,
        "gears": 6,
        "gear_ratios": {-1: -3.45, 0: 0.0, 1: 3.65, 2: 2.18, 3: 1.52, 4: 1.12, 5: 0.86, 6: 0.69},
        "low_range": False,
        "wheelbase": 2.67,
        "track": 1.56,
        "wheel_r": 0.35,
        "wheel_w": 0.24,
        "engine_type": "diesel",
        "palette": {
            "body": (236, 240, 244),      # Glacier White (near-white for crisp shading)
            "roof": (224, 228, 234),
            "trim": (40, 44, 50),
            "grille": (32, 36, 42),
            "glass": (46, 84, 116),
            "headlight": (255, 252, 224),
            "taillight": (205, 34, 34),
            "signal": (255, 165, 30),
            "spare": (32, 34, 38),
            "edge": (215, 225, 238),
        },
        "faces": _build_duster_mesh(),
    },
    "panda": {
        "name": "Fiat Panda 4x4 (Mk1 141A)",
        "short": "PANDA 4x4",
        "mass": 890.0,
        "power": 54.0,
        "max_kmh": 135.0,
        "gears": 5,
        "gear_ratios": {-1: -3.72, 0: 0.0, 1: 4.55, 2: 2.48, 3: 1.62, 4: 1.15, 5: 0.88},
        "low_range": True,  # Ultra-low 1st gear Steyr-Puch crawling
        "wheelbase": 2.16,
        "track": 1.34,
        "wheel_r": 0.29,
        "wheel_w": 0.19,
        "engine_type": "petrol_buzz",
        "palette": {
            "body": (205, 48, 42),        # Rosso Corsa Red
            "roof": (195, 44, 38),
            "trim": (36, 38, 42),
            "grille": (32, 35, 40),
            "glass": (54, 92, 124),
            "headlight": (255, 252, 220),
            "taillight": (210, 30, 30),
            "signal": (255, 165, 30),
            "spare": (30, 32, 36),
            "edge": (255, 155, 145),
        },
        "faces": _build_panda_mesh(),
    },
    "niva": {
        "name": "Lada Niva 1.7i (VAZ-2121)",
        "short": "LADA NIVA",
        "mass": 1210.0,
        "power": 83.0,
        "max_kmh": 137.0,
        "gears": 5,
        "gear_ratios": {-1: -3.53, 0: 0.0, 1: 3.67, 2: 2.10, 3: 1.36, 4: 1.00, 5: 0.82},
        "low_range": True,
        "wheelbase": 2.20,
        "track": 1.46,
        "wheel_r": 0.34,
        "wheel_w": 0.22,
        "engine_type": "petrol_rough",
        "palette": {
            "body": (48, 108, 66),        # Classic Taiga Forest Green
            "roof": (44, 100, 60),
            "trim": (175, 182, 190),      # Chrome bumpers
            "grille": (30, 34, 38),
            "glass": (52, 88, 118),
            "headlight": (255, 250, 210),
            "taillight": (205, 34, 34),
            "signal": (255, 175, 25),
            "spare": (32, 34, 38),
            "edge": (145, 230, 165),
        },
        "faces": _build_niva_mesh(),
    },
    "defender": {
        "name": "Land Rover Defender 90 (300Tdi)",
        "short": "DEFENDER 90",
        "mass": 1720.0,
        "power": 111.0,
        "max_kmh": 130.0,
        "gears": 5,
        "gear_ratios": {-1: -3.44, 0: 0.0, 1: 3.69, 2: 2.13, 3: 1.40, 4: 1.00, 5: 0.77},
        "low_range": True,
        "wheelbase": 2.36,
        "track": 1.54,
        "wheel_r": 0.39,
        "wheel_w": 0.26,
        "engine_type": "diesel_heavy",
        "palette": {
            "body": (178, 158, 112),      # Camel Trophy / Limestone Sand
            "roof": (235, 238, 240),      # Classic White Alpine Roof
            "trim": (38, 40, 44),
            "grille": (28, 30, 34),
            "glass": (50, 88, 118),
            "headlight": (255, 248, 208),
            "taillight": (205, 32, 32),
            "signal": (255, 170, 25),
            "spare": (30, 32, 36),
            "edge": (245, 232, 190),
        },
        "faces": _build_defender_mesh(),
    },
}

# Model-specific low-cost trim geometry. Single-sided outward-wound panels
# are intentionally offset from the body to avoid coplanar fighting.
def _side_panel(side, z0, z1, y0, y1, x0, x1, mat):
    pts = [(side*x0,y0,z0),(side*x1,y1,z0),(side*x1,y1,z1),(side*x0,y0,z1)]
    return (pts if side > 0 else list(reversed(pts)), mat)


def _rear_panel(x0,x1,y0,y1,z,mat):
    return ([(x0,y0,z),(x0,y1,z),(x1,y1,z),(x1,y0,z)],mat)


def _add_details():
    configs = {
        'duster': (.88,.82,1.04,1.58,-1.55,.25,-2.185,.76,2.19),
        'panda': (.76,.72,.94,1.49,-1.20,.30,-1.75,.68,1.74),
        'niva': (.82,.78,1.00,1.63,-1.18,.32,-1.95,.72,1.95),
        'defender': (.88,.82,1.14,1.80,-1.76,.50,-1.92,.69,2.01),
    }
    for key, car in VEHICLES.items():
        bx,gx,base,roof,z0,z1,rear,plate_y,front=configs[key]
        pal=car['palette']; pal.update(plate=(218,225,218), rubber=(28,32,36), metal=(142,153,159))
        details=[]
        for side in (-1,1):
            top_x = gx if key=='defender' else {'duster':.68,'panda':.64,'niva':.66}[key]
            mid=(z0+z1)*.5
            # Window pillars, external door handles and rocker cladding.
            details.append(_side_panel(side,mid-.045,mid+.045,base+.018,roof-.015,gx+.016,top_x+.016,'trim'))
            details.append(_side_panel(side,mid-.24,mid-.06,base-.13,base-.075,bx+.018,bx+.018,'trim'))
            details.append(_side_panel(side,z0+.12,z1-.08,.48,.56,bx+.018,bx+.018,'rubber'))
            # Mirrors in unmistakable silhouette.
            a,b=sorted((side*(gx+.015),side*(bx+.19)))
            details += _box_faces(a,b,base+.10,base+.20,z1+.05,z1+.19,mat='trim',skip=('bottom',))
        # Plate panels sit behind the bumper plane; the Defender spare is higher.
        details.append(_rear_panel(-.22,.22,plate_y-.20,plate_y-.08,rear,'plate'))
        if key=='duster':
            for sx in (-1,1):
                a,b=sorted((sx*.47,sx*.70))
                details.append(_rear_panel(a,b,.83,.87,-2.186,'headlight'))
        elif key=='niva':
            details.append(_rear_panel(-.32,.32,.67,.73,-1.95,'trim'))
        elif key=='panda':
            details.append(_rear_panel(-.49,.49,.47,.55,-1.751,'trim'))
        else:
            # Cylindrical rear spare rather than the original square block.
            car['low_faces'] = list(car['faces'])
            car['faces']=[(pts,mat) for pts,mat in car['faces'] if mat!='spare']
            for rad,z,mat in ((.38,-2.20,'spare'),(.24,-2.21,'metal'),(.09,-2.22,'trim')):
                pts=[(math.cos(a*math.tau/12)*rad,1.02+math.sin(a*math.tau/12)*rad,z) for a in reversed(range(12))]
                details.append((pts,mat))
            for a in range(12):
                t,u=a*math.tau/12,(a+1)*math.tau/12
                details.append(([(.38*math.cos(t),1.02+.38*math.sin(t),-1.88),(.38*math.cos(u),1.02+.38*math.sin(u),-1.88),(.38*math.cos(u),1.02+.38*math.sin(u),-2.20),(.38*math.cos(t),1.02+.38*math.sin(t),-2.20)],'spare'))
        car['detail_faces']=details

_add_details()
WHEEL_COLORS={'tire_tread':(28,30,34),'tire_side':(46,50,56),'rim':(153,164,173),'hub':(68,77,86)}

VEHICLE_ORDER = ["duster", "panda", "niva", "defender"]


def build_wheel_polys(cx, cy, cz, radius, width, steer, spin, sides=8):
    """Builds solid wheel tread + hub polygons for crisp Stunts-style chunky tires."""
    cs, ss = math.cos(steer), math.sin(steer)
    ring_l = []
    ring_r = []
    for i in range(sides):
        ang = spin + (i / sides) * math.tau
        ly = math.cos(ang) * radius
        lz = math.sin(ang) * radius
        for side_x, target in ((-width * 0.5, ring_l), (width * 0.5, ring_r)):
            rx = side_x * cs + lz * ss
            rz = -side_x * ss + lz * cs
            target.append((cx + rx, cy + ly, cz + rz))
    # Return outer sidewall, inner sidewall, and tread quads
    polys = [
        (ring_r, "tire_side"),
        (list(reversed(ring_l)), "tire_side"),
    ]
    for i in range(sides):
        j = (i + 1) % sides
        polys.append(([ring_l[j], ring_r[j], ring_r[i], ring_l[i]], "tire_tread"))
    # Visible outer wheel face: rotating alloy/steel rim and contrasting hub.
    outer = 1 if cx >= 0 else -1
    for scale, offset, material in ((.65,.006,'rim'),(.24,.012,'hub')):
        ring=[]
        for i in range(sides):
            a=spin+i*math.tau/sides
            y,z=math.cos(a)*radius*scale,math.sin(a)*radius*scale
            x=outer*(width*.5+offset)
            ring.append((cx+x*cs+z*ss,cy+y,cz-x*ss+z*cs))
        polys.append((ring if outer>0 else list(reversed(ring)),material))
    return polys

def _front_panel(x0,x1,y0,y1,z,mat):
    return ([(x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z)],mat)

def _new_car(key, base, name, short, mass,power,kmh,wb,track,r,w,colour,engine,drive):
    import copy
    car=copy.deepcopy(VEHICLES[base]); car.update(name=name,short=short,mass=mass,power=power,max_kmh=kmh,wheelbase=wb,track=track,wheel_r=r,wheel_w=w,engine_type=engine,drive=drive)
    car['palette'].update(body=colour,roof=colour,edge=tuple(min(255,c+65) for c in colour)); car['low_range']=drive=='4WD'
    VEHICLES[key]=car; VEHICLE_ORDER.append(key)
_new_car('yugo','panda','Zastava Yugo 55 Rally','YUGO 55',880.,65.,145.,2.15,1.35,.27,.19,(230,185,50),'petrol_buzz','FWD')
_new_car('golf','panda','Volkswagen Golf II Rally','GOLF II',1050.,112.,175.,2.47,1.43,.30,.20,(55,113,185),'petrol_rough','FWD')
_new_car('samurai','niva','Suzuki Samurai SJ413','SAMURAI',990.,64.,132.,2.03,1.30,.33,.22,(225,215,190),'petrol_rough','4WD')
from bodywork import build_body
for key,car in VEHICLES.items():
    car.setdefault('drive','4WD')
    car['palette'].update(plate=(226,229,220),metal=(156,167,175),reverse=(239,231,210))
    if key=='duster': car['palette'].update(body=(236,240,244),roof=(233,237,241),edge=(215,225,238))
    if key=='samurai': car['palette'].update(roof=(35,39,42))
    car['faces'],car['detail_faces']=build_body(key,car,_box_faces,_front_panel,_rear_panel,_round_lamp)
    car['low_faces']=car['faces']

from mesh_edges import edge_masks
for car in VEHICLES.values():
    car['wire_low']=edge_masks(car['faces'])
    car['wire_high']=edge_masks(car['faces']+car['detail_faces'])
