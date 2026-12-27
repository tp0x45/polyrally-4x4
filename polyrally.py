#!/usr/bin/env python3
"""
polyrally.py - v0.13.3 Stunts-Inspired 4x4 Off-Road & Rally Simulator
Features:
- Seven regional vehicles ([1]-[7]): Duster, Panda, Niva, Defender, Yugo, Golf II and Samurai —
  rendered with flat-shaded directional
  lighting, back-face culling, and crisp edge lines (toggleable wireframe on [V]).
- Suspension pitch, brake dive, corner roll, and mogul articulation.
- 4 Classic Camera Modes ([F1]-[F4]):
  * F1: Stunts-style Cockpit (vehicle-specific rotating wheel and analog gauges)
  * F2: Smoothed Chase Cam
  * F3: TV Broadcast / Trackside Tripod Cam (auto-panning & zooming)
  * F4: Helicopter Orbit Cam
- Built-in VCR Replay Mode ([P]): Play/Pause, Rewind, Slow-Mo (0.5x), Fast-Forward (2x)
  with live camera switching ([F1]-[F4]).
- Pure-Python synthesized retro engine & surface audio ([S] mute toggle).
"""

import json
import math
import random
import sys
import time
from pathlib import Path
import os
# Opt-in; set SDL hints before Pygame initializes.
if "--software-safe" in sys.argv:
    os.environ.setdefault("SDL_FRAMEBUFFER_ACCELERATION", "0")
    os.environ.setdefault("SDL_RENDER_DRIVER", "software")
import pygame

RECORDS_FILE = Path.home() / ".local" / "share" / "polyrally-4x4" / "records.json"


def load_records() -> dict:
    from persistence import read_records
    return read_records(RECORDS_FILE)


def save_records(records: dict):
    from persistence import write_records
    try:
        write_records(RECORDS_FILE, records)
    except OSError as exc:
        print(f"Could not save records: {exc}", file=sys.stderr)


def lan_error_screen(screen, clock, font, font_lg, message):
    """Show a persistent error instead of silently closing a GUI-launched session."""
    import textwrap
    w,h=screen.get_size()
    while True:
        clock.tick(30)
        for event in pygame.event.get():
            if event.type==pygame.QUIT or (event.type==pygame.KEYDOWN and event.key in (pygame.K_ESCAPE,pygame.K_RETURN)):
                return
        screen.fill((19,29,39))
        screen.blit(font_lg.render('LAN SESSION ENDED',True,(245,209,133)),(24,30))
        for i,line in enumerate(textwrap.wrap(str(message)[:400],width=max(28,min(76,(w-48)//10)))):
            screen.blit(font.render(line,True,(235,223,207)),(24,85+i*25))
        screen.blit(font.render('ENTER / ESC: close game',True,(175,204,218)),(24,h-45))
        pygame.display.flip()

from audio import RetroAudio
from broadcast import BroadcastDirector, save_screenshot
from replay import ReplayManager
from physics import STEP, PROFILES, DriverInput, automatic_controls, longitudinal_step, step_budget, calibrated_final_drive
from vehicles import VEHICLE_ORDER, VEHICLES, build_wheel_polys, WHEEL_COLORS
from world import get_all_stages
from terrain import CELL, vertex, road_info, collide, river_distance, coast_water
from menu_art import draw_menu_art, draw_route_thumbnail
from visual_design import THEMES, menu_layout, overview, sign_faces
from race import crossed_gate, FinishProgress, next_crossed_gate
from stunts import approaching_loop, ramp_height, ramp_grade, ramp_contains, loop_pose, loop_entry, loop_step, BRANCH_ANGLE, loop_lane, loop_wrong_entry, ramp_sample, ramp_launch, stunt_yaw, stunt_forward, stunt_velocity, stunt_local, stunt_world
from particles import spray_samples, make_sprites
from cockpit import Cockpit, gear_motion
from impact_fx import impact_event, recent_impacts, camera_shake, samples as impact_samples, cached_haze as haze_color
from terrain import nearest_road, height_at
from driving_assist import DrivingAssist, shift_chirp
from rivals import RaceField, Course, supports_race, player_contact
from ghost import load_ghost, save_ghost, ghost_pose
import trail as trail_model
from render_perf import mesh_bound, prepared_spruce, face_facing, blend_pose, blend_rivals, sphere_visible, prop_bounds, lod_level, TextCache, FrameMonitor, road_quad, ProjectionCache
from vehicle_lod import simplified_body
from mountain_world import ScenePainter
from visibility import GROUNDED_TYPES, supported_prop, RoadOccluders
from world_integrity import Recovery, shoulder_faces, ordinary_road_visible, collider_outlines, terrain_occludes, MOUNTAIN_STAGES
from hud import DEFAULT_HUD, Panels, layout as hud_layout
from stability import HUD_MODES, clip_code, deck_planes, deck_visible, PerformanceCapture

from surfaces import SURFACES, SURFACE_KEYS
from vehicle_dynamics import VehicleState, VehicleConfig, VehicleCommand, step_vehicle

RESOLUTIONS = [
    (800, 600),
    (1024, 600),
    (1280, 760),
    (1600, 900),
    (1920, 1080),
]
NEAR_Z = 0.55
LIGHT_DIR = (0.42, 0.80, 0.42)  # Normalized-ish directional sun


def world_to_cam(wx, wy, wz, cam_x, cam_y, cam_z, cos_y, sin_y, cos_p=1.0, sin_p=0.0):
    dx = wx - cam_x
    dy = wy - cam_y
    dz = wz - cam_z
    rx = dx * cos_y + dz * sin_y
    rz0 = -dx * sin_y + dz * cos_y
    # Pitch around camera X axis
    ry = dy * cos_p - rz0 * sin_p
    rz = dy * sin_p + rz0 * cos_p
    return rx, ry, rz


def cam_to_screen(rx, ry, rz, fov, cx, cy):
    return cx + (rx * fov) / rz, cy - (ry * fov) / rz


def clip_line(p1, p2, fov, cx, cy):
    x1, y1, z1 = p1
    x2, y2, z2 = p2
    if z1 < NEAR_Z and z2 < NEAR_Z:
        return None
    if z1 < NEAR_Z:
        t = (NEAR_Z - z1) / (z2 - z1)
        x1, y1, z1 = x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, NEAR_Z
    elif z2 < NEAR_Z:
        t = (NEAR_Z - z2) / (z1 - z2)
        x2, y2, z2 = x2 + (x1 - x2) * t, y2 + (y1 - y2) * t, NEAR_Z
    return cam_to_screen(x1, y1, z1, fov, cx, cy), cam_to_screen(x2, y2, z2, fov, cx, cy)


def clip_poly(poly_cam, fov, cx, cy):
    if not poly_cam:
        return []
    inside = 0
    for p in poly_cam:
        inside += p[2] >= NEAR_Z
    if not inside:
        return []
    if inside == len(poly_cam):
        return [(cx+x*fov/z,cy-y*fov/z) for x,y,z in poly_cam]
    clipped = []
    n = len(poly_cam)
    for i in range(n):
        curr = poly_cam[i]
        prev = poly_cam[(i - 1) % n]
        c_in = curr[2] >= NEAR_Z
        p_in = prev[2] >= NEAR_Z
        if c_in:
            if not p_in:
                t = (NEAR_Z - prev[2]) / (curr[2] - prev[2])
                clipped.append((prev[0] + (curr[0] - prev[0]) * t, prev[1] + (curr[1] - prev[1]) * t, NEAR_Z))
            clipped.append(curr)
        elif p_in:
            t = (NEAR_Z - prev[2]) / (curr[2] - prev[2])
            clipped.append((prev[0] + (curr[0] - prev[0]) * t, prev[1] + (curr[1] - prev[1]) * t, NEAR_Z))
    return [cam_to_screen(x, y, z, fov, cx, cy) for x, y, z in clipped]


def face_normal(p0, p1, p2):
    ax, ay, az = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
    bx, by, bz = p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2]
    nx = ay * bz - az * by
    ny = az * bx - ax * bz
    nz = ax * by - ay * bx
    L = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
    return nx / L, ny / L, nz / L


def shade_color(base_rgb, normal_world, flat_bright=False):
    if flat_bright:
        return base_rgb
    dot = normal_world[0] * LIGHT_DIR[0] + normal_world[1] * LIGHT_DIR[1] + normal_world[2] * LIGHT_DIR[2]
    mult = 0.58 + 0.48 * max(0.0, dot)
    return (
        min(255, max(0, int(base_rgb[0] * mult))),
        min(255, max(0, int(base_rgb[1] * mult))),
        min(255, max(0, int(base_rgb[2] * mult))),
    )


def local_to_world_car(lx, ly, lz, cx, cy, cz, yaw, pitch, roll):
    # Apply roll (Z), pitch (X), then yaw (Y)
    cr, sr = math.cos(roll), math.sin(roll)
    x1 = lx * cr - ly * sr
    y1 = lx * sr + ly * cr
    z1 = lz

    cp, sp = math.cos(pitch), math.sin(pitch)
    x2 = x1
    y2 = y1 * cp - z1 * sp
    z2 = y1 * sp + z1 * cp

    cyaw, syaw = math.cos(yaw), math.sin(yaw)
    wx = cx + x2 * cyaw + z2 * syaw
    wy = cy + y2
    wz = cz - x2 * syaw + z2 * cyaw
    return wx, wy, wz


def car_transform(cx, cy, cz, yaw, pitch, roll):
    cr,sr,cp,sp,ca,sa = math.cos(roll),math.sin(roll),math.cos(pitch),math.sin(pitch),math.cos(yaw),math.sin(yaw)
    cache = {}
    def transform(v):
        if not isinstance(v, tuple): v = tuple(v)
        if v not in cache:
            x,y,z=v
            a,b=x*cr-y*sr,x*sr+y*cr
            c,d=b*cp-z*sp,b*sp+z*cp
            cache[v]=(cx+a*ca+d*sa,cy+c,cz-a*sa+d*ca)
        return cache[v]
    return transform


def sample_road_info(x, z, stage):
    return road_info(stage,x,z)


def draw_solid_box(screen, bx, by, bz, bw, bd, bh, col_wall, col_roof,
                   cam_x, cam_y, cam_z, cos_c, sin_c, cos_p, sin_p, fov, cx, cy, wireframe=False, painter=None):
    draw=pygame.draw if painter is None else painter
    hw, hd = bw * 0.5, bd * 0.5
    v = [
        (bx - hw, by, bz - hd), (bx + hw, by, bz - hd), (bx + hw, by + bh, bz - hd), (bx - hw, by + bh, bz - hd),
        (bx - hw, by, bz + hd), (bx + hw, by, bz + hd), (bx + hw, by + bh, bz + hd), (bx - hw, by + bh, bz + hd),
    ]
    quads = [
        ([v[0], v[3], v[2], v[1]], col_wall),
        ([v[4], v[5], v[6], v[7]], col_wall),
        ([v[0], v[4], v[7], v[3]], col_wall),
        ([v[1], v[2], v[6], v[5]], col_wall),
        ([v[3], v[7], v[6], v[2]], col_roof),
    ]
    for q_w, col in quads:
        n_w = face_normal(q_w[0], q_w[1], q_w[2])
        # Back-face cull in world space against vector from face to camera
        to_cam = (cam_x - q_w[0][0], cam_y - q_w[0][1], cam_z - q_w[0][2])
        if n_w[0] * to_cam[0] + n_w[1] * to_cam[1] + n_w[2] * to_cam[2] <= 0.0:
            continue
        q_c = [world_to_cam(*p, cam_x, cam_y, cam_z, cos_c, sin_c, cos_p, sin_p) for p in q_w]
        if painter is not None: painter.depth=sum(p[2] for p in q_c)/len(q_c)
        poly = clip_poly(q_c, fov, cx, cy)
        if len(poly) >= 3:
            if not wireframe:
                draw.polygon(screen, shade_color(col, n_w), poly)
            if wireframe==1: draw_retro_face(screen,q_c,poly,tuple(range(len(q_c))),col,fov,cx,cy,painter=painter)
            else: draw.polygon(screen, (25, 28, 32) if not wireframe else col, poly, 1)


def draw_static_faces(screen, faces, cam_x, cam_y, cam_z, cos_c, sin_c, cos_p, sin_p, fov, cx, cy, wireframe=False, cull=False, painter=None):
    if not faces: return
    draw=pygame.draw if painter is None else painter
    queue=[]; projected={}; horizontal=cx/fov+.10
    # Cache point outcodes. The safety margin also covers thin outlines.
    vertical=screen is not None and hasattr(screen,"get_height")
    top=cy/fov+.10; bottom=(screen.get_height()-cy)/fov+.10 if vertical else 0.
    def project(p):
        key=p if isinstance(p,tuple) else tuple(p)
        try: return projected[key]
        except KeyError:
            q=world_to_cam(*key,cam_x,cam_y,cam_z,cos_c,sin_c,cos_p,sin_p)
            x,y,z=q
            code=(1 if z<NEAR_Z else 0)|(2 if x < -z*horizontal else 0)|(4 if x > z*horizontal else 0)|(8 if vertical and y > z*top else 0)|(16 if vertical and -y > z*bottom else 0)
            result=projected[key]=(q,code)
            return result
    for points,col in faces:
        if cull and wireframe!=2:
            n=face_normal(*points[:3]); p=points[0]
            if n[0]*(cam_x-p[0])+n[1]*(cam_y-p[1])+n[2]*(cam_z-p[2])<=0: continue
        cp=[]; code=31; depth=0.
        for p in points:
            q,out=project(p); cp.append(q); code &= out; depth+=q[2]
        if code: continue
        queue.append((depth/len(cp),cp,col))
    # The mountain painter already performs a single stable global depth sort.
    if painter is None: queue.sort(key=lambda v:v[0],reverse=True)
    for depth,cp,col in queue:
        if painter is not None: painter.depth=depth
        poly=clip_poly(cp,fov,cx,cy)
        if len(poly)>=3:
            if not wireframe: draw.polygon(screen,col,poly)
            elif wireframe==1: draw_retro_face(screen,cp,poly,(1,3) if len(cp)==4 else range(len(cp)),col,fov,cx,cy,painter=painter)
            else: draw.polygon(screen,col,poly,1)


def draw_ramp_3d(screen, ramp, *args):
    draw_static_faces(screen,ramp['faces'],*args,cull=True)


def draw_loop_3d(screen, loop, *args):
    draw_static_faces(screen,loop['faces_far'] if (loop['x']-args[0])**2+(loop['z']-args[2])**2>150**2 else loop['faces'],*args)


def draw_retro_face(screen,cam_pts,poly,edges,colour,fov,cx,cy,painter=None):
    draw=pygame.draw if painter is None else painter
    draw.polygon(screen,(14,22,29),poly)
    for j in edges:
        line=clip_line(cam_pts[j],cam_pts[(j+1)%len(cam_pts)],fov,cx,cy)
        if line: draw.line(screen,colour,line[0],line[1],1)


def run_start_menu(screen, clock, stages, font, font_sm, font_lg, state, allow_lan=False):
    """Interactive Start Screen Menu with Resolution Switcher and centered 3D rotating 4x4 turntable."""
    items = ["START DRIVE", "VEHICLE", "ENGINE TUNE", "STAGE", "RACE MODE", "OPPONENTS", "LAPS", "ASSIST", "RESOLUTION", "TRANSMISSION", "PHYSICS", "DETAIL", "RENDER MODE", "AUDIO", "AI LEVEL", "EXIT"]
    if allow_lan:items.insert(-1,"LAN MULTIPLAYER")
    sel = 0
    spin_yaw = 0.6
    artwork_cache = {}
    route_cache = {}
    overlay_cache = {}
    menu_text = TextCache(pygame,256)

    while True:
        W, H = screen.get_size()
        dt = min(clock.tick(60) / 1000.0, 0.05)
        spin_yaw += dt * 0.75

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False, screen
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_F12:
                    save_screenshot(pygame,screen)
                elif event.key == pygame.K_ESCAPE:
                    return False, screen
                elif event.key == pygame.K_UP:
                    sel = (sel - 1) % len(items)
                elif event.key == pygame.K_DOWN:
                    sel = (sel + 1) % len(items)
                elif event.key in (pygame.K_LEFT, pygame.K_RIGHT):
                    delta = 1 if event.key == pygame.K_RIGHT else -1
                    cur = items[sel]
                    if cur == "VEHICLE":
                        idx = (VEHICLE_ORDER.index(state["car_key"]) + delta) % len(VEHICLE_ORDER)
                        state["car_key"] = VEHICLE_ORDER[idx]
                    elif cur == "STAGE":
                        state["stage_idx"] = (state["stage_idx"] + delta) % len(stages)
                    elif cur == "RACE MODE":
                        modes=("TIME TRIAL","GHOST","QUICK RACE")
                        state['race_mode']=modes[(modes.index(state['race_mode'])+delta)%len(modes)]
                    elif cur == "OPPONENTS":
                        state['opponents']=(state['opponents']-1+delta)%3+1
                    elif cur == "LAPS":
                        laps=(1,3,5); state['laps']=laps[(laps.index(state['laps'])+delta)%3]
                    elif cur == "ASSIST":
                        state['assist']=not state['assist']
                    elif cur == "RESOLUTION":
                        state["res_idx"] = (state["res_idx"] + delta) % len(RESOLUTIONS)
                        nw, nh = RESOLUTIONS[state["res_idx"]]
                        screen = pygame.display.set_mode((nw, nh))
                        W, H = nw, nh
                    elif cur == "ENGINE TUNE":
                        state["rally_tuned"] = not state["rally_tuned"]
                    elif cur == "TRANSMISSION":
                        state["auto_gear"] = not state["auto_gear"]
                    elif cur == "PHYSICS":
                        state["profile"] = PROFILES[1 - PROFILES.index(state["profile"])]
                    elif cur == "DETAIL":
                        state["detail"] = "HIGH" if state["detail"] == "LOW" else "LOW"
                    elif cur == "RENDER MODE":
                        state["wireframe_only"] = (int(state["wireframe_only"])+1)%3
                    elif cur == "AI LEVEL":
                        levels=("EASY","NORMAL","HARD"); state["difficulty"]=levels[(levels.index(state["difficulty"])+ (delta if event.key in (pygame.K_LEFT,pygame.K_RIGHT) else 1))%3]
                    elif cur == "AUDIO":
                        state["muted"] = not state["muted"]
                elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    cur = items[sel]
                    if cur == "START DRIVE":
                        return True, screen
                    elif cur == "LAN MULTIPLAYER":
                        from lan_setup import run_setup
                        args=run_setup(pygame,screen,clock,font,font_sm,font_lg,state,stages)
                        if args is not None:state["lan_args"]=args;return True,screen
                    elif cur == "EXIT":
                        return False, screen
                    elif cur == "VEHICLE":
                        idx = (VEHICLE_ORDER.index(state["car_key"]) + 1) % len(VEHICLE_ORDER)
                        state["car_key"] = VEHICLE_ORDER[idx]
                    elif cur == "STAGE":
                        state["stage_idx"] = (state["stage_idx"] + 1) % len(stages)
                    elif cur == "RACE MODE":
                        modes=("TIME TRIAL","GHOST","QUICK RACE")
                        state['race_mode']=modes[(modes.index(state['race_mode'])+1)%len(modes)]
                    elif cur == "OPPONENTS":
                        state['opponents']=(state['opponents']-1+1)%3+1
                    elif cur == "LAPS":
                        laps=(1,3,5); state['laps']=laps[(laps.index(state['laps'])+1)%3]
                    elif cur == "ASSIST":
                        state['assist']=not state['assist']
                    elif cur == "RESOLUTION":
                        state["res_idx"] = (state["res_idx"] + 1) % len(RESOLUTIONS)
                        nw, nh = RESOLUTIONS[state["res_idx"]]
                        screen = pygame.display.set_mode((nw, nh))
                        W, H = nw, nh
                    elif cur == "ENGINE TUNE":
                        state["rally_tuned"] = not state["rally_tuned"]
                    elif cur == "TRANSMISSION":
                        state["auto_gear"] = not state["auto_gear"]
                    elif cur == "PHYSICS":
                        state["profile"] = PROFILES[1 - PROFILES.index(state["profile"])]
                    elif cur == "DETAIL":
                        state["detail"] = "HIGH" if state["detail"] == "LOW" else "LOW"
                    elif cur == "RENDER MODE":
                        state["wireframe_only"] = (int(state["wireframe_only"])+1)%3
                    elif cur == "AI LEVEL":
                        levels=("EASY","NORMAL","HARD"); state["difficulty"]=levels[(levels.index(state["difficulty"])+ (delta if event.key in (pygame.K_LEFT,pygame.K_RIGHT) else 1))%3]
                    elif cur == "AUDIO":
                        state["muted"] = not state["muted"]

        # --- DRAW START SCREEN (RESPONSIVE TO ANY RESOLUTION) ---
        art_key=(W,H,state['stage_idx'])
        if art_key not in artwork_cache:
            if len(artwork_cache)>5: artwork_cache.clear()
            artwork_cache[art_key]=draw_menu_art(W,H,stages[state['stage_idx']]['id'])
        screen.blit(artwork_cache[art_key],(0,0))

        layout=menu_layout(W,H,len(items)); margin=layout['margin']
        pygame.draw.rect(screen,(12,20,29),pygame.Rect(0,0,W,80))
        pygame.draw.rect(screen,(232,179,77),pygame.Rect(margin,17,5,47))
        title_s=menu_text.render(font_lg,"POLY RALLY 4x4",(245,209,133))
        screen.blit(title_s,(margin+16,17))
        sub_s=menu_text.render(font_sm,"RALLY  /  STUNTS  /  OFF-ROAD     v0.13.3",(184,207,218),W-2*margin-16)
        screen.blit(sub_s,(margin+16,50))
        hint=menu_text.render(font_sm,"UP/DOWN: SELECT   LEFT/RIGHT: CHANGE   ENTER: DRIVE",(184,207,218))
        if W>=1100: screen.blit(hint,(W-margin-hint.get_width(),50))

        car = VEHICLES[state["car_key"]]
        st = stages[state["stage_idx"]]
        rw, rh = RESOLUTIONS[state["res_idx"]]
        values = {
            "START DRIVE": ">>> LAUNCH <<<",
            "VEHICLE": car["name"],
            "ENGINE TUNE": "RALLY TUNED" if state["rally_tuned"] else "STOCK",
            "STAGE": st["title"],
            "RESOLUTION": f"{rw} x {rh}",
            "RACE MODE": state["race_mode"] if supports_race(st,st["routes"][0]) else "4X4 TRIAL" if st.get("trail") else "ROUTE / SOLO",
            "OPPONENTS": str(state["opponents"]) if state["race_mode"]=="QUICK RACE" and supports_race(st,st["routes"][0]) else "--",
            "LAPS": str(state["laps"]) if state["race_mode"]=="QUICK RACE" and supports_race(st,st["routes"][0]) and st["roads"][0]["loop"] else "1",
            "ASSIST": "ON (KEYBOARD)" if state["assist"] else "OFF",
            "TRANSMISSION": "AUTOMATIC" if state["auto_gear"] else "MANUAL (A/Z)",
            "PHYSICS": state["profile"],
            "DETAIL": state["detail"],
            "RENDER MODE": ("SOLID", "RETRO WIRE", "DEBUG MESH")[int(state["wireframe_only"])],
            "AUDIO": "MUTED" if state["muted"] else "SYNTH ON",
            "AI LEVEL": state["difficulty"],
            "LAN MULTIPLAYER": "HOST / JOIN",
            "EXIT": "QUIT TO DESKTOP",
        }

        left_w=layout["left"]; top_y=layout["top"]; spec_h=layout["spec"]; panel_h=layout["panel_h"]
        panel = pygame.Rect(margin, top_y, left_w, panel_h)
        pygame.draw.rect(screen, (12, 18, 26), panel, border_radius=8)
        pygame.draw.rect(screen, (70, 95, 125), panel, 2, border_radius=8)

        row_step = layout["step"]
        row_font=font_sm if W<=1024 or row_step<24 else font
        for i, key in enumerate(items):
            y_row = top_y + 10 + i * row_step
            is_sel = (i == sel)
            row_rect = pygame.Rect(margin + 12, y_row, left_w - 24, row_step - 3)
            if is_sel:
                pygame.draw.rect(screen, (36, 56, 82), row_rect, border_radius=5)
                pygame.draw.rect(screen, (255, 180, 65), row_rect, 2, border_radius=5)
            col_k = (255, 215, 95) if is_sel else (180, 195, 210)
            col_v = (255, 255, 255) if is_sel else (140, 165, 190)
            ty=row_rect.centery-row_font.get_height()//2
            key_surface=menu_text.render(row_font,key,col_k)
            screen.blit(key_surface,(row_rect.x+8,ty))
            available=max(30,row_rect.w-key_surface.get_width()-26)
            v_surf=menu_text.render(row_font,values[key],col_v,available)
            screen.blit(v_surf,(row_rect.right-v_surf.get_width()-8,ty))

        # Vehicle Specs Card (bottom-left)
        spec_rect = pygame.Rect(margin, panel.bottom + layout["gap"], left_w, spec_h)
        pygame.draw.rect(screen, (12, 18, 26), spec_rect, border_radius=8)
        pygame.draw.rect(screen, car["palette"]["edge"], spec_rect, 2, border_radius=8)
        spec_lines = [
            f"VEHICLE SPECS: {car['name']}",
            f"  GEARBOX: {car['gears']}-Speed  |  TOP SPEED: ~{int(car['max_kmh'])} km/h  |  LOW RANGE: {'YES' if car['low_range'] else 'NO'}",
            f"  MASS: {int(car['mass'])} kg  |  POWER: {int(car['power'])} hp  |  WHEELBASE: {car['wheelbase']:.2f} m",
            "UP/DOWN Select | LEFT/RIGHT Change | ENTER Drive",
        ]
        for idx, line in enumerate(spec_lines):
            line_s = font_sm.render(line, True, (220, 235, 245) if idx > 0 else car["palette"]["edge"])
            if line_s.get_width() > spec_rect.w - 20:
                line_s = pygame.transform.smoothscale(line_s, (spec_rect.w - 20, line_s.get_height()))
            screen.blit(line_s, (spec_rect.x + 12, spec_rect.y + 10 + idx * 22))

        # Right Panel: Centered Live 3D Rotating 4x4 Turntable Preview!
        tt_x,tt_y,tt_w,tt_h=layout['garage']
        turntable=pygame.Rect(tt_x,tt_y,tt_w,tt_h)
        overlay_key=(tt_w,tt_h)
        if overlay_key not in overlay_cache:
            overlay=pygame.Surface((tt_w,tt_h),pygame.SRCALPHA); overlay.fill((14,20,30,102))
            overlay_cache[overlay_key]=overlay
        screen.blit(overlay_cache[overlay_key],turntable.topleft)
        pygame.draw.rect(screen,(100,127,143),turntable,2,border_radius=8)
        lbl_t=menu_text.render(font,f"GARAGE / {car['short']}",(230,218,186),tt_w-20)
        screen.blit(lbl_t,(turntable.centerx-lbl_t.get_width()//2,turntable.y+10))
        rx,ry,rw,rh=layout['route']; route_panel=pygame.Rect(rx,ry,rw,rh)
        pygame.draw.rect(screen,(20,29,37),route_panel,border_radius=8)
        pygame.draw.rect(screen,(100,127,143),route_panel,2,border_radius=8)
        mw=max(92,int(rw*.40)); mh=rh-16
        key=(st['id'],mw,mh)
        if key not in route_cache:
            if len(route_cache)>=18: route_cache.clear()
            route_cache[key]=(draw_route_thumbnail(st,mw,mh),overview(st,mw,mh)[3])
        thumb,length=route_cache[key]; screen.blit(thumb,(rx+7,ry+8))
        category,desc,_=THEMES[st['id']]; tx=rx+mw+15; tw=max(20,rx+rw-tx-8)
        for i,(text_,colour,ff) in enumerate(((category,(240,195,110),font_sm),(st['title'],(235,240,242),font_sm),(f"MAIN ROAD  {length/1000:.2f} km",(165,194,205),font_sm),(desc,(165,194,205),font_sm),("GREEN START / WHITE FINISH",(129,201,167),font_sm))):
            screen.blit(menu_text.render(ff,text_,colour,tw),(tx,ry+10+i*19))

        # Camera looks slightly DOWN toward car center (0, 0.9, 0) from (0, 2.0, -6.2)
        # Note: world_to_cam uses ry = dy*cos_p - rz0*sin_p, so negative sin_p pitches DOWN!
        cam_x, cam_y, cam_z = 0.0, 2.0, -6.2
        pitch_down = -0.18
        cos_c, sin_c = 1.0, 0.0
        cos_p, sin_p = math.cos(pitch_down), math.sin(pitch_down)
        fov_t = min(tt_w, tt_h) * 1.10
        cx_t, cy_t = float(turntable.centerx), float(turntable.centery + 12)

        # Draw subtle turntable platform ring under the 4x4
        ring_pts = [
            world_to_cam(math.cos(k / 24 * math.tau) * 2.7, 0.0, math.sin(k / 24 * math.tau) * 2.7,
                         cam_x, cam_y, cam_z, cos_c, sin_c, cos_p, sin_p)
            for k in range(24)
        ]
        for k in range(24):
            seg = clip_line(ring_pts[k], ring_pts[(k + 1) % 24], fov_t, cx_t, cy_t)
            if seg:
                pygame.draw.line(screen, (52, 72, 96), seg[0], seg[1], 2)

        pal = car["palette"]
        render_polys = []

        for face_idx,(f_local, mat) in enumerate(car["faces"] + car["detail_faces"]):
            fw = [local_to_world_car(v[0], v[1], v[2], 0.0, 0.0, 0.0, spin_yaw, 0.0, 0.0) for v in f_local]
            n_w = face_normal(fw[0], fw[1], fw[2])
            to_cam = (cam_x - fw[0][0], cam_y - fw[0][1], cam_z - fw[0][2])
            if state["wireframe_only"] != 2 and (n_w[0] * to_cam[0] + n_w[1] * to_cam[1] + n_w[2] * to_cam[2] <= 0.0):
                continue
            fc = [world_to_cam(*p, cam_x, cam_y, cam_z, cos_c, sin_c, cos_p, sin_p) for p in fw]
            avg_z = sum(p[2] for p in fc) / len(fc)
            col = shade_color(pal.get(mat, pal["body"]), n_w, flat_bright=(mat in ("headlight", "taillight", "signal")))
            render_polys.append((avg_z, fc, col, pal["edge"], car["wire_high"][face_idx]))

        hw, hz = car["track"] * 0.5, car["wheelbase"] * 0.5
        for wx_o, wz_o in ((-hw, hz), (hw, hz), (-hw, -hz), (hw, -hz)):
            for w_poly, w_mat in build_wheel_polys(wx_o, car["wheel_r"], wz_o, car["wheel_r"], car["wheel_w"], 0.0, 0.0, sides=12):
                fw = [local_to_world_car(v[0], v[1], v[2], 0.0, 0.0, 0.0, spin_yaw, 0.0, 0.0) for v in w_poly]
                if state['wireframe_only'] != 2:
                    normal = face_normal(fw[0],fw[1],fw[2])
                    if sum(n*(c-v) for n,c,v in zip(normal,(cam_x,cam_y,cam_z),fw[0])) <= 0: continue
                fc = [world_to_cam(*p, cam_x, cam_y, cam_z, cos_c, sin_c, cos_p, sin_p) for p in fw]
                avg_z = sum(p[2] for p in fc) / len(fc)
                render_polys.append((avg_z, fc, WHEEL_COLORS[w_mat], (140, 148, 158), (1,3) if w_mat=="tire_tread" else tuple(range(len(fc)))))

        render_polys.sort(key=lambda item: item[0], reverse=True)
        for _, fc, col, edge_col, edges in render_polys:
            poly_2d = clip_poly(fc, fov_t, cx_t, cy_t)
            if len(poly_2d) >= 3:
                if not state["wireframe_only"]:
                    pygame.draw.polygon(screen, col, poly_2d)
                    # Clean shaded garage preview.
                else:
                    if state['wireframe_only']==2:
                        pygame.draw.polygon(screen, edge_col, poly_2d, 1)
                    else:
                        draw_retro_face(screen,fc,poly_2d,edges,edge_col,fov_t,cx_t,cy_t)

        pygame.display.flip()

def main():
    lan_playback='--lan-replay' in sys.argv
    lan_mode = '--host' in sys.argv or '--join' in sys.argv or lan_playback
    lan = None
    lan_failure = None
    if lan_mode:
        from lan import options, Host, Client, Playback, track_hash, host_join_lines
        lan_args=options(sys.argv[1:])
    pygame.mixer.pre_init(22050, -16, 2, 512)
    pygame.init()
    pygame.joystick.init()
    joysticks = [pygame.joystick.Joystick(i) for i in range(pygame.joystick.get_count())]
    for js in joysticks:
        js.init()

    W, H = 1280, 760
    screen = pygame.display.set_mode((W, H))
    pygame.display.set_caption("Poly Rally 4x4 v0.13.3 — Stunts-Style 4x4 Rally & TV Replay")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("monospace", 15, bold=True)
    font_sm = pygame.font.SysFont("monospace", 13, bold=True)
    font_lg = pygame.font.SysFont("monospace", 24, bold=True)

    spray_sprites = make_sprites(pygame)
    cockpit = Cockpit(pygame)
    audio = RetroAudio()
    replay = ReplayManager()
    stages = get_all_stages()
    for st in stages:
        st["_prop_bounds"]=[mesh_bound(p) if p['type']=='structure' else prop_bounds(p) for p in st["scenery"]]
        st['_spruce_meshes']={id(p):prepared_spruce(p) for p in st['scenery'] if st.get('mountain_corridor') and p['type']=='spruce'}
        segments=[]
        for road in st['roads']:
            pts=road['points']; n=len(pts)
            for i in range(n if road['loop'] else n-1):
                a,b=pts[i],pts[(i+1)%n]; e1,e2=road['_edges'][i],road['_edges'][(i+1)%n]
                center=tuple((x+y)*.5 for x,y in zip(a,b))
                radius=math.dist(a,b)*.5+max(math.hypot(*e1),math.hypot(*e2))*1.6+3
                key=road['seg_surfaces'][i] if i<len(road['seg_surfaces']) else st['default_surface']
                banks=road.get('banks',())
                bank1,bank2=(banks[i],banks[(i+1)%n]) if banks else (0.,0.)
                deck=road_quad(a,b,e1,e2,bank1,bank2)
                wet_deck=road_quad(a,b,e1,e2,bank1,bank2,st['trail_water'][-1]) if st.get('trail') else deck
                bridge=i in road.get('_bridge_segments',())
                shoulders=(st['_corridor_shoulders'].get((0,i),()) if st.get('mountain_corridor') else shoulder_faces(st,deck,(e1,e2))) if (st['id'] in MOUNTAIN_STAGES or st.get('banked_road')) and not bridge and key!='water' else ()
                segments.append((center,radius,key,(i,bridge,*a,*b,e1,e2),deck,wet_deck,deck_planes(deck),shoulders))
        st['_render_segments']=segments
        st['_terrain_colors']={}

    simple_models={k:simplified_body(k) for k in VEHICLES}
    text_cache=TextCache(pygame); hud_panels=Panels(pygame); monitor=FrameMonitor(); map_cache={}; radar_cache={}; lod_state={}
    menu_state = {
        "car_key": "duster",
        "rally_tuned": False,
        "stage_idx": 0,
        "res_idx": 2,  # Default 1280x760
        "profile": "ARCADE",
        "detail": "HIGH",
        "auto_gear": True,
        "wireframe_only": False,
        "muted": False,
        "race_mode": "QUICK RACE", "opponents": 3, "laps": 1, "assist": True, "difficulty": "NORMAL",
    }
    if not lan_mode:
        ok,screen=run_start_menu(screen,clock,stages,font,font_sm,font_lg,menu_state,allow_lan=True)
        if ok and 'lan_args' in menu_state:
            from lan import options, Host, Client, Playback, track_hash, host_join_lines
            lan_args=options(menu_state.pop('lan_args'));lan_mode=True
    if lan_mode:
        menu_state.update(car_key=lan_args.car,rally_tuned=lan_args.tuned,assist=not lan_args.no_assist,detail='LOW' if lan_args.low else 'HIGH',res_idx=lan_args.res,opponents=0)
        screen=pygame.display.set_mode(RESOLUTIONS[lan_args.res])
        try:
            lan=Playback(lan_args.lan_replay) if lan_playback else Host(next(s for s in stages if s['id']==lan_args.stage),lan_args) if lan_args.host else Client(lan_args)
            print('LAN lobby:',lan.status(),flush=True)
            if lan_args.host:
                print(f'LAN host listening on UDP port {lan.port}. Client join commands:',flush=True)
                for line in host_join_lines(lan.addresses,lan.port):
                    print('  '+line,flush=True)
                if lan.addresses[0][0]=='127.0.0.1':
                    print('Loopback only: no external LAN IPv4 address detected.',flush=True)
                elif len(lan.addresses)>1:
                    print('Choose the address on the same network as the client (not a VPN/virtual adapter).',flush=True)
            waiting=True
            while waiting and not lan.started and not lan.error:
                clock.tick(60); now=time.monotonic(); lan.poll(now)
                for event in pygame.event.get():
                    if event.type==pygame.QUIT or event.type==pygame.KEYDOWN and event.key==pygame.K_ESCAPE: waiting=False
                    elif event.type==pygame.KEYDOWN and pygame.K_1<=event.key<=pygame.K_7: lan.select_car(VEHICLE_ORDER[event.key-pygame.K_1])
                    elif event.type==pygame.KEYDOWN and event.key==pygame.K_RETURN and lan.is_host: lan.start()
                screen.fill((19,29,39))
                settings=lan.settings or {}
                lines=['POLY RALLY 4x4 — LAN '+settings.get('mode','FREE DRIVE'),lan.status(),f'Stage: {settings.get("stage","connecting")} | Physics: {settings.get("profile","-")}',f'Boost: {settings.get("boost","-")} | UDP port: {lan_args.port}', '']
                if lan_args.host:
                    lines[-2]=f'Boost: {settings.get("boost","-")} | UDP port: {lan.port}'
                    lines[-1:] = [f'Join: {addr}:{lan.port} ({name})' for addr,name in lan.addresses[:3]]
                    if len(lan.addresses)>3: lines.append('More addresses in host terminal')
                    lines.append('')
                lines += [f'P{i+1} | {VEHICLES[k]["short"]} | {"TUNED" if tuned else "STOCK"}' for i,k,tuned in lan.lobby()]
                if settings.get('mode')=='QUICK RACE': lines += [f'Race: {settings["laps"]} lap(s) | {settings["ai"]} AI | {settings["difficulty"]}']
                if not lan.is_host and getattr(lan,'selection_pending',False): lines += ['Waiting for car selection confirmation...']
                lines += ['', 'ENTER: start when all slots are filled' if lan.is_host else 'Waiting for host to start', '1-7: select own car | ESC: leave']
                for i,line in enumerate(lines): screen.blit((font_lg if i==0 else font).render(line,True,(227,235,229)),(24,24+30*i))
                pygame.display.flip()
            ok=waiting and lan.started and not lan.error
            if ok:
                menu_state['stage_idx']=next(i for i,st in enumerate(stages) if st['id']==lan.settings['stage'])
                if str(stages[menu_state['stage_idx']].get('route_revision','0101'))!=str(lan.settings.get('revision')) or track_hash(stages[menu_state['stage_idx']])!=lan.settings.get('track_hash'): raise ValueError('Stage revision mismatch')
                menu_state['profile']=lan.settings['profile']
                local_row=next(r for r in lan.rows if r[0]==lan.slot)
                menu_state.update(car_key=local_row[1],rally_tuned=local_row[10])
            else:
                if lan.error:
                    lan_failure=lan.error; print(lan.error,file=sys.stderr)
                lan.close()
        except (OSError,ValueError) as exc:
            lan_failure=f'LAN setup failed: {exc}'; print(lan_failure,file=sys.stderr); ok=False
            if lan: lan.close()
    if not ok:
        audio.stop_all()
        if lan_failure: lan_error_screen(screen,clock,font,font_lg,lan_failure)
        pygame.quit()
        sys.exit(0)
    W, H = screen.get_size()
    if menu_state["muted"]:
        audio.muted = True

    stage_idx = menu_state["stage_idx"]
    route_idx = 0

    def spawn_stage(s_idx, r_idx):
        st = stages[s_idx]
        rt = st["routes"][r_idx % len(st["routes"])]
        sx, sy, sz = rt["start"]
        pts = st["roads"][0]["points"]
        best_yaw = 0.0
        best_d2 = 1e18
        for i in range(len(pts) - 1):
            d2 = (pts[i][0] - sx) ** 2 + (pts[i][2] - sz) ** 2
            if d2 < best_d2:
                best_d2 = d2
                best_yaw = math.atan2(pts[i + 1][0] - pts[i][0], pts[i + 1][2] - pts[i][2])
        replay.clear()
        best_yaw=rt.get("yaw",best_yaw)
        return float(sx), float(sy), float(sz), best_yaw, rt, st["default_surface"]

    car_x, car_y, car_z, car_yaw, active_route, surface_override = spawn_stage(stage_idx, route_idx)
    car_key = menu_state["car_key"]
    wireframe_only = menu_state["wireframe_only"]
    cam_mode = 2  # 1=Cockpit, 2=Chase, 3=TV Broadcast, 4=Heli
    awd_lock = True
    low_range = False
    auto_gear = menu_state["auto_gear"]
    rally_tuned = menu_state["rally_tuned"]
    car_vy = 0.0
    vx, vz = 0.0, 0.0
    in_loop = None
    loop_angle = 0.0
    loop_offset = loop_velocity = loop_entry_speed = 0.0
    loop_exit_right = False
    loop_cooldown = 0.0
    off_road = False
    is_drifting = False
    gear = 1
    prev_gear = 1
    speed = 0.0
    steer_filtered = 0.0
    steer_angle = 0.0
    wheel_spin = 0.0
    rpm = 950.0
    pitch_vis = 0.0
    roll_vis = 0.0
    wiper_phase = 0.0
    stopped_hold_timer = 0.0
    brake_lights_on = False
    surface_override_manual = False
    pulse_phase = 0.0
    heli_angle = 0.0

    stage_timer = 0.0
    goal_reached = False
    last_finish_time = None
    earned_medal = ""
    records = load_records()
    next_split_idx = 0
    current_splits: list[float] = []
    split_banner_text = ""
    split_banner_col = (100, 255, 145)
    split_banner_timer = 0.0

    rng = random.Random(9)
    weather_particles = [[rng.uniform(0, W), rng.uniform(0, H), rng.uniform(0.7, 1.3)] for _ in range(110)]

    accumulator = 0.0
    replay_live = None
    chase_pose = None
    throttle = 0.0
    surface_key = surface_override
    running = True
    fps_caps=(60,120,0,30); cap_idx=0; perf=False
    route_invalid=False; off_course_time=0.; jump_done=False; loop_done=False; mixed_tune=False; boost=1.; boost_used=False; stunt_score=0; jump_start=None; jump_time=0.; drift_time=0.; boost_active=False; impact_cd=0.
    assist=DrivingAssist(); field=None; ghosts=(); ghost_key=None; active_lap=1; lap_count=1; rivals_visible=(); race_position=1; race_elapsed=0.; finish_position=None; race_setup=True; countdown=0.; progress=None; missed_gates=0; lap_missed=0; finish_valid=None
    prev_pose=None; prev_rivals=()
    director=BroadcastDirector(); screenshot_pending=False; broadcast_time=0.; tv_label="TRACKSIDE"
    hud_mode=DEFAULT_HUD; capture=PerformanceCapture(); previous_trace=None; previous_start=None; trace_session=0
    recovery=Recovery((car_x,car_y,car_z,car_yaw)); recover_requested=False; collision_debug=False
    player_state=VehicleState()
    while running:
        wait_start=time.perf_counter()
        frame_dt = min(clock.tick(fps_caps[cap_idx]) / 1000.0, 0.10)
        wait_ms=(time.perf_counter()-wait_start)*1000
        frame_start=time.perf_counter()
        monitor.begin(frame_start)
        if capture.active and previous_trace is not None and previous_start is not None:
            capture.append(dict(previous_trace,frame_ms=(frame_start-previous_start)*1000,wait_ms=wait_ms))
            if len(capture.rows)>=capture.LIMIT: capture.stop()
        previous_start=frame_start
        dt = frame_dt
        restart = False
        pulse_phase += dt * 4.0
        heli_angle += dt * 0.45 if not replay.active else dt*.45*replay.rate
        broadcast_time+=dt

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                key = event.key
                if lan_mode and key==pygame.K_ESCAPE:
                    running=False; break
                if lan_mode:
                    viewer=lan if lan_playback else lan.replay if lan.is_host else None
                    if viewer is not None:
                        if key in (pygame.K_SPACE,pygame.K_p) and (lan_playback or key==pygame.K_SPACE): viewer.rate=0. if viewer.rate else 1.; continue
                        if key==pygame.K_LEFT: viewer.rate=-2.; continue
                        if key==pygame.K_RIGHT: viewer.rate=2.; continue
                        if key==pygame.K_UP: viewer.rate=1.; continue
                        if key==pygame.K_DOWN: viewer.rate=.5; continue
                        if key==pygame.K_TAB:
                            viewer.cycle_focus(); chase_pose=None; director.reset(); lod_state.clear(); audio.stop_all(); continue
                    if key==pygame.K_u and viewer is None:
                        lan.request_recovery();continue
                    if lan.is_host and key in (pygame.K_F5,pygame.K_PAUSE,pygame.K_i,pygame.K_r,pygame.K_p):
                        if key in (pygame.K_F5,pygame.K_PAUSE): lan.toggle_pause()
                        elif key==pygame.K_i:
                            if lan.toggle_replay():
                                chase_pose=None; director.reset(); lod_state.clear(); audio.stop_all()
                        elif key==pygame.K_r:
                            if lan.replay is None:
                                try:
                                    path=lan.save_replay()
                                    if path: print(f'LAN replay saved before restart: {path}')
                                    if lan.restart(): chase_pose=None; director.reset(); lod_state.clear(); audio.stop_all()
                                except OSError as exc: print(f'LAN restart cancelled: archive save failed: {exc}',file=sys.stderr)
                        elif key==pygame.K_p:
                            try:
                                path=lan.save_replay()
                                if path: print(f'LAN replay saved: {path}')
                            except OSError as exc: print(f'LAN replay save failed: {exc}',file=sys.stderr)
                        continue
                if lan_mode and key not in (pygame.K_F1,pygame.K_F2,pygame.K_F3,pygame.K_F4,pygame.K_F8,pygame.K_F9,pygame.K_F10,pygame.K_F11,pygame.K_F12,pygame.K_c,pygame.K_v,pygame.K_s,pygame.K_j,pygame.K_h):
                    continue
                if key == pygame.K_F12:
                    screenshot_pending=True
                elif key in (pygame.K_p,pygame.K_i):
                    director.reset()
                    if replay.active:
                        replay.stop_playback()
                        (car_x, car_y, car_z, car_yaw, pitch_vis, roll_vis, steer_angle, wheel_spin, speed, rpm, gear, brake_lights_on, surface_key) = replay_live
                        replay_live = None
                        rivals_visible=field.poses() if field else ghost_pose(ghosts,stage_timer,car_key)
                        chase_pose = None
                    elif (replay.start_recent(15.) if key==pygame.K_i else replay.start_playback()):
                        replay_live = (car_x, car_y, car_z, car_yaw, pitch_vis, roll_vis, steer_angle, wheel_spin, speed, rpm, gear, brake_lights_on, surface_key)
                        cam_mode = 3
                        chase_pose = None
                    accumulator = 0.0
                    prev_pose=None; prev_rivals=(); lod_state.clear()
                    audio.stop_all()
                elif key in (pygame.K_F1, pygame.K_F2, pygame.K_F3, pygame.K_F4):
                    director.reset()
                    cam_mode = key - pygame.K_F1 + 1
                    chase_pose = None
                elif key == pygame.K_c:
                    director.reset()
                    cam_mode = cam_mode % 4 + 1
                    chase_pose = None
                elif key == pygame.K_v:
                    wireframe_only = (int(wireframe_only)+1)%3
                elif key == pygame.K_s:
                    audio.toggle_mute()
                elif key == pygame.K_F9:
                    cap_idx=(cap_idx+1)%len(fps_caps)
                elif key == pygame.K_F10:
                    perf=not perf
                elif key == pygame.K_j:
                    collision_debug=not collision_debug
                elif key == pygame.K_u and not replay.active:
                    recover_requested=True
                elif key == pygame.K_h:
                    hud_mode=(hud_mode+1)%len(HUD_MODES)
                elif key == pygame.K_F11:
                    if capture.active: capture.stop()
                    else: capture.start(); previous_trace=None; print("Performance capture started (F11 to save)")
                elif key == pygame.K_F8:
                    menu_state['detail'] = 'LOW' if menu_state['detail'] == 'HIGH' else 'HIGH'
                elif replay.active:
                    if key == pygame.K_SPACE: replay.rate = 0.0 if replay.rate else 1.0
                    elif key == pygame.K_LEFT: replay.rate = -2.0
                    elif key == pygame.K_RIGHT: replay.rate = 2.0
                    elif key == pygame.K_DOWN: replay.rate = 0.5
                    elif key == pygame.K_UP: replay.rate = 1.0
                    elif key == pygame.K_ESCAPE:
                        replay.stop_playback()
                        (car_x, car_y, car_z, car_yaw, pitch_vis, roll_vis, steer_angle, wheel_spin, speed, rpm, gear, brake_lights_on, surface_key) = replay_live
                        replay_live = None
                        rivals_visible=field.poses() if field else ghost_pose(ghosts,stage_timer,car_key)
                        chase_pose = None
                        accumulator = 0.0
                        prev_pose=None; prev_rivals=(); lod_state.clear()
                elif key == pygame.K_ESCAPE:
                    audio.stop_all()
                    menu_state.update(car_key=car_key, stage_idx=stage_idx, auto_gear=auto_gear,
                                      rally_tuned=rally_tuned, wireframe_only=wireframe_only, muted=audio.muted)
                    ok, screen = run_start_menu(screen, clock, stages, font, font_sm, font_lg, menu_state)
                    if not ok:
                        running = False
                        break
                    W, H = screen.get_size()
                    car_key = menu_state['car_key']
                    stage_idx = menu_state['stage_idx']
                    route_idx = 0
                    auto_gear = menu_state['auto_gear']
                    rally_tuned = menu_state['rally_tuned']
                    wireframe_only = menu_state['wireframe_only']
                    audio.muted = menu_state['muted']
                    weather_particles = [[rng.uniform(0, W), rng.uniform(0, H), rng.uniform(.7, 1.3)] for _ in range(110)]
                    restart = True
                    surface_override_manual = False
                    clock.tick()
                    if capture.active: capture.stop()
                    previous_trace=None; previous_start=None
                    monitor.reset(); frame_start=time.perf_counter(); monitor.begin(frame_start)
                    map_cache.clear()
                elif pygame.K_1 <= key <= pygame.K_7:
                    car_key = VEHICLE_ORDER[key - pygame.K_1]
                    restart = True
                elif key == pygame.K_d: awd_lock = not awd_lock if VEHICLES[car_key]["drive"]=="4WD" else False
                elif key == pygame.K_l: low_range = not low_range if VEHICLES[car_key]['low_range'] else False
                elif key == pygame.K_e:
                    rally_tuned = not rally_tuned
                    if stage_timer>0 and not goal_reached: mixed_tune=True
                elif key == pygame.K_m:
                    stage_idx = (stage_idx + 1) % len(stages)
                    route_idx = 0
                    surface_override_manual = False
                    restart = True
                elif key == pygame.K_n:
                    route_idx = (route_idx + 1) % len(stages[stage_idx]['routes'])
                    restart = True
                elif key == pygame.K_w and not stages[stage_idx].get('trail'):
                    surface_override_manual = True
                    surface_override = SURFACE_KEYS[(SURFACE_KEYS.index(surface_override) + 1) % len(SURFACE_KEYS)]
                    restart = True
                elif key == pygame.K_t:
                    auto_gear = not auto_gear
                elif key == pygame.K_a and not auto_gear:
                    gear = min(3 if stages[stage_idx].get('trail') else VEHICLES[car_key]['gears'], gear + 1)
                elif key == pygame.K_z and not auto_gear:
                    gear = max(-1, gear - 1)
                elif key == pygame.K_r: restart = True
        if not running:
            break
        if restart:
            trace_session+=1
            old_surface = surface_override
            car_x, car_y, car_z, car_yaw, active_route, surface_override = spawn_stage(stage_idx, route_idx)
            if surface_override_manual: surface_override = old_surface
            surface_key = surface_override
            speed = car_vy = vx = vz = steer_filtered = steer_angle = wheel_spin = pitch_vis = roll_vis = 0.0
            rpm = 950.0
            gear = prev_gear = 1
            stopped_hold_timer = loop_angle = loop_cooldown = stage_timer = split_banner_timer = 0.0
            next_split_idx = 0
            in_loop = None
            loop_exit_right = False
            current_splits = []
            last_finish_time = None
            earned_medal = split_banner_text = ''
            goal_reached = off_road = is_drifting = brake_lights_on = False
            low_range = bool(stages[stage_idx].get('trail') and VEHICLES[car_key]['low_range'])
            awd_lock = VEHICLES[car_key]["drive"]=="4WD"
            route_invalid=False; off_course_time=0.; jump_done=False; loop_done=False; mixed_tune=False; boost=1.; boost_used=False; stunt_score=0; jump_start=None; jump_time=0.; drift_time=0.; boost_active=False; impact_cd=0.
            throttle = 0.0
            accumulator = 0.0
            chase_pose = None
            director.reset()
            race_setup=True
            recovery=Recovery((car_x,car_y,car_z,car_yaw)); recover_requested=False
            prev_pose=None; prev_rivals=(); lod_state.clear()
        stage = stages[stage_idx]
        car = VEHICLES[car_key]
        if car["drive"]!="4WD": awd_lock=False
        is_trail=bool(stage.get('trail'))
        if is_trail:
            surface_override_manual=False
            if race_setup: low_range=bool(car['low_range'])
        max_gears = 3 if is_trail else car['gears']
        gear_ratios = car['gear_ratios']
        profile = menu_state['profile']
        top_speed_mps = car['max_kmh'] * (1.25 if rally_tuned else 1.) * (.55 if low_range else 1.) / 3.6
        race_mode=menu_state['race_mode'] if supports_race(stage,active_route) else 'TIME TRIAL'
        if active_route.get('free'): race_mode='FREE DRIVE'
        if is_trail: race_mode='4X4 TRIAL'
        # Separate records by assist, tune, surface, mode and lap count.
        solo_key=f"{stage.get('route_revision','0101')}::{stage['id']}::{active_route['name']}::{car_key}::{'RALLY' if rally_tuned else 'STOCK'}::{profile}::{surface_override if surface_override_manual else 'NATIVE'}::ASSIST{int(menu_state['assist'])}"
        if lan_mode:
            race_mode='LAN REPLAY' if lan_playback else 'LAN '+lan.settings['mode']; race_setup=False; field=None
            active_route=stage['routes'][0] if lan.settings.get('mode')=='QUICK RACE' and not lan_playback else dict(active_route,free=True,strict=False,splits=[],required_jump=False,required_loop=False)
        if race_setup:
            assist=DrivingAssist(); active_lap=1; race_elapsed=0.; finish_position=None; race_position=1
            field=RaceField(stage,active_route,car_key,menu_state['opponents'],menu_state['laps'],menu_state['difficulty']) if race_mode=='QUICK RACE' else None
            lap_count=field.laps if field else 1
            countdown=3. if field else 0.
            progress=FinishProgress(field.course if field else Course(stage,active_route)) if supports_race(stage,active_route) or is_trail else None
            missed_gates=0; lap_missed=0; finish_valid=None
            ghost_key=solo_key; ghosts=load_ghost(ghost_key) if race_mode=='GHOST' else ()
            rivals_visible=field.poses() if field else (); race_setup=False
        rec_key=solo_key if not field else f"{solo_key}::RACE::{lap_count}::{len(field.cars)}::AI{field.difficulty}::0111"

        # --- LIVE PHYSICS OR VCR REPLAY PLAYBACK ---
        render_tuned=rally_tuned
        if lan_mode:
            keys=pygame.key.get_pressed()
            command=VehicleCommand(float(bool(keys[pygame.K_UP])),float(bool(keys[pygame.K_DOWN])),float(bool(keys[pygame.K_SPACE])),float(bool(keys[pygame.K_RIGHT]))-float(bool(keys[pygame.K_LEFT])),boost=bool(keys[pygame.K_b] or (keys[pygame.K_UP] and (keys[pygame.K_LCTRL] or keys[pygame.K_RCTRL]))),hold=bool(keys[pygame.K_UP] and (keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT])))
            now=time.monotonic(); lan.advance(command,frame_dt,now)
            if lan.error:
                lan_failure=lan.error; print('LAN ended:',lan.error,file=sys.stderr); break
            rows=lan.presentation(now)
            view_slot=lan.view_slot if lan.is_host else lan.slot
            local=next((r for r in rows if r[0]==view_slot),None)
            if local is None: continue
            car_key=local[1]; car=VEHICLES[car_key]; max_gears=car["gears"]; gear_ratios=car["gear_ratios"]
            car_x,car_y,car_z,car_yaw,pitch_vis,roll_vis,steer_angle,wheel_spin=local[2]
            speed,rpm,gear,brake_lights_on,surface_key,stunt_score,loop_flag,rally_tuned,boost,off_road,is_drifting,jump_done,loop_done=local[3:]
            in_loop={} if loop_flag else None
            awd_lock=car["drive"]=="4WD"
            rivals_visible=tuple((r[1],*r[2],r[6],False) for r in rows if r[0]!=view_slot)
            lan_telemetry=tuple((r[1],r[3],r[5]) for r in rows if r[0]!=view_slot)
            lan_viewer=lan if lan_playback else lan.replay if lan.is_host else None
            lan_frozen=(not lan_playback and lan.phase!='LIVE' and lan_viewer is None)
            lan_audio_paused=lan_frozen or (lan_viewer is not None and lan_viewer.rate<=0)
            stage_timer=(lan_viewer.tick if lan_viewer is not None else lan.session.tick if lan.is_host else lan.tick)*STEP
            if lan_viewer is not None: race_mode='LAN REPLAY'
            elif lan.settings.get('mode')=='QUICK RACE':
                own_result=next((r for r in lan.results if r[0]==view_slot),None)
                if own_result: next_split_idx=own_result[2]
                elapsed=max(0.,stage_timer-3.)
                if lan.results and all(r[3] is not None for r in lan.results):elapsed=max(r[3] for r in lan.results)*STEP
                stage_timer=elapsed
            render_tuned=rally_tuned; throttle=command.throttle; route_invalid=True
            audio_start=time.perf_counter()
            audio.update(car['engine_type'],rpm,throttle,speed,surface_key,tuned=rally_tuned,replay_paused=lan_audio_paused)
        elif replay.active:
            frame = replay.step(dt)
            if frame:
                (car_x, car_y, car_z, car_yaw, pitch_vis, roll_vis,
                 steer_angle, wheel_spin, speed, rpm, gear, brake_lights_on, surface_key) = frame[:13]
                render_tuned=frame[13] if len(frame)>13 else rally_tuned
                rivals_visible=frame[14] if len(frame)>14 else ()
            else:
                surface_key = surface_override
            audio_start=time.perf_counter()
            audio.update(car["engine_type"], rpm, 0.35 if abs(speed) > 1.0 else 0.05, speed, surface_key, replay_paused=(replay.rate == 0.0), tuned=render_tuned)
        else:
            ticks, accumulator = step_budget(accumulator, frame_dt)
            dt = STEP
            for _ in range(ticks):
                prev_pose=(car_x,car_y,car_z,car_yaw,pitch_vis,roll_vis,steer_angle,wheel_spin)
                prev_rivals=rivals_visible
                if countdown>0.:
                    countdown=max(0.,countdown-dt)
                    if countdown<1e-6: countdown=0.
                    rpm=950.; throttle=0.; continue
                # Never sweep a checkpoint across a recovery discontinuity.
                automatic_recovery=recovery.observe(stage,(car_x,car_y,car_z,car_yaw),car_vy,in_loop is not None or abs(car_vy)>.5,dt,active_route.get('free',False))
                if recover_requested or automatic_recovery:
                    anchor=recovery.recover(tuple((c.x,c.y,c.z) for c in field.cars) if field else ())
                    if anchor is None and not all(map(math.isfinite,(car_x,car_y,car_z,car_yaw,car_vy))):
                        # Invalid floating-point state must never reach projection.
                        anchor=recovery.recover()
                    if anchor is not None:
                        car_x,car_y,car_z,car_yaw=anchor
                        speed=vx=vz=car_vy=steer_filtered=steer_angle=pitch_vis=roll_vis=0.
                        gear=prev_gear=1; rpm=950.; stopped_hold_timer=0.; throttle=0.
                        surface_key=surface_override if surface_override_manual else road_info(stage,car_x,car_z)[2]
                        off_road=is_drifting=brake_lights_on=False
                        in_loop=None; loop_angle=0.; loop_cooldown=0.; loop_exit_right=False
                        jump_start=None; jump_time=0.; drift_time=0.; boost_active=False
                        assist=DrivingAssist(); chase_pose=None; director.reset(); prev_pose=None; prev_rivals=()
                        if progress: progress.last=None
                        if not active_route.get('free') and not goal_reached:
                            route_invalid=True; stage_timer+=5.; jump_done=loop_done=False
                        split_banner_text='RECOVERY / +5s / UNRANKED' if not active_route.get('free') and not goal_reached else 'RECOVERED TO SAFE ROAD'
                        split_banner_col=(255,210,80); split_banner_timer=3.; off_course_time=0.
                        recover_requested=False
                        continue
                    recover_requested=True
                    split_banner_text='RECOVERY WAITING FOR CLEAR ROAD'; split_banner_col=(255,210,80); split_banner_timer=1.
                keys = pygame.key.get_pressed()
                throttle_in = 1.0 if keys[pygame.K_UP] else 0.0
                brake_in = 1.0 if keys[pygame.K_DOWN] else 0.0
                handbrake = 1.0 if keys[pygame.K_SPACE] else 0.0
                raw_steer = (-1.0 if keys[pygame.K_LEFT] else 0.0) + (1.0 if keys[pygame.K_RIGHT] else 0.0)

                analog_wheel = False
                analog_pedals = False
                steer_target_norm = raw_steer
                if joysticks:
                    js = joysticks[0]
                    if js.get_numaxes() >= 1 and abs(js.get_axis(0)) > 0.04:
                        steer_target_norm = js.get_axis(0)
                        analog_wheel = True
                    if js.get_numaxes() >= 3:
                        g_ax = (1.0 - js.get_axis(1)) * 0.5
                        b_ax = (1.0 - js.get_axis(2)) * 0.5
                        if g_ax > 0.08:
                            throttle_in = g_ax
                            analog_pedals = True
                        if b_ax > 0.08:
                            brake_in = b_ax
                            analog_pedals = True

                command=VehicleCommand(throttle_in,brake_in,handbrake,steer_target_norm,analog_wheel,analog_pedals,
                    bool(keys[pygame.K_b] or (keys[pygame.K_UP] and (keys[pygame.K_LCTRL] or keys[pygame.K_RCTRL]))),
                    bool(keys[pygame.K_UP] and (keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT])))
                config=VehicleConfig(car_key,profile,rally_tuned,awd_lock,low_range,auto_gear,menu_state['assist'],surface_override if surface_override_manual else None)
                (
                    player_state.car_x, player_state.car_y, player_state.car_z, player_state.car_yaw, player_state.car_vy,
                    player_state.vx, player_state.vz, player_state.in_loop, player_state.loop_angle, player_state.loop_offset,
                    player_state.loop_velocity, player_state.loop_entry_speed, player_state.loop_exit_right, player_state.loop_cooldown, player_state.off_road,
                    player_state.is_drifting, player_state.gear, player_state.prev_gear, player_state.speed, player_state.steer_filtered,
                    player_state.steer_angle, player_state.wheel_spin, player_state.rpm, player_state.pitch_vis, player_state.roll_vis,
                    player_state.stopped_hold_timer, player_state.brake_lights_on, player_state.throttle, player_state.surface_key, player_state.jump_done,
                    player_state.loop_done, player_state.boost, player_state.boost_used, player_state.stunt_score, player_state.jump_start,
                    player_state.jump_time, player_state.drift_time, player_state.boost_active, player_state.impact_cd, player_state.split_banner_text,
                    player_state.split_banner_col, player_state.split_banner_timer, player_state.assist,
                ) = (
                    car_x, car_y, car_z, car_yaw, car_vy,
                    vx, vz, in_loop, loop_angle, loop_offset,
                    loop_velocity, loop_entry_speed, loop_exit_right, loop_cooldown, off_road,
                    is_drifting, gear, prev_gear, speed, steer_filtered,
                    steer_angle, wheel_spin, rpm, pitch_vis, roll_vis,
                    stopped_hold_timer, brake_lights_on, throttle, surface_key, jump_done,
                    loop_done, boost, boost_used, stunt_score, jump_start,
                    jump_time, drift_time, boost_active, impact_cd, split_banner_text,
                    split_banner_col, split_banner_timer, assist,
                )
                result=step_vehicle(player_state,config,stage,command,dt)
                (
                    car_x, car_y, car_z, car_yaw, car_vy,
                    vx, vz, in_loop, loop_angle, loop_offset,
                    loop_velocity, loop_entry_speed, loop_exit_right, loop_cooldown, off_road,
                    is_drifting, gear, prev_gear, speed, steer_filtered,
                    steer_angle, wheel_spin, rpm, pitch_vis, roll_vis,
                    stopped_hold_timer, brake_lights_on, throttle, surface_key, jump_done,
                    loop_done, boost, boost_used, stunt_score, jump_start,
                    jump_time, drift_time, boost_active, impact_cd, split_banner_text,
                    split_banner_col, split_banner_timer, assist,
                ) = (
                    player_state.car_x, player_state.car_y, player_state.car_z, player_state.car_yaw, player_state.car_vy,
                    player_state.vx, player_state.vz, player_state.in_loop, player_state.loop_angle, player_state.loop_offset,
                    player_state.loop_velocity, player_state.loop_entry_speed, player_state.loop_exit_right, player_state.loop_cooldown, player_state.off_road,
                    player_state.is_drifting, player_state.gear, player_state.prev_gear, player_state.speed, player_state.steer_filtered,
                    player_state.steer_angle, player_state.wheel_spin, player_state.rpm, player_state.pitch_vis, player_state.roll_vis,
                    player_state.stopped_hold_timer, player_state.brake_lights_on, player_state.throttle, player_state.surface_key, player_state.jump_done,
                    player_state.loop_done, player_state.boost, player_state.boost_used, player_state.stunt_score, player_state.jump_start,
                    player_state.jump_time, player_state.drift_time, player_state.boost_active, player_state.impact_cd, player_state.split_banner_text,
                    player_state.split_banner_col, player_state.split_banner_timer, player_state.assist,
                )
                previous_position,was_in_loop,fx,fz,impact=result.previous_position,result.was_in_loop,result.fx,result.fz,result.impact
                for kind,payload in result.events:
                    if kind=='shift': audio.play_shift(**payload)
                    else: audio.play_effect(payload)

                # Shared race clock: live opponents and player start together.
                if field or abs(speed)>.2 or race_elapsed>0.:
                    race_elapsed+=dt
                    if field:
                        field.step(dt,race_elapsed,profile,surface_override if surface_override_manual else None,
                                   (car_x,car_z,active_lap,abs(speed)) if not goal_reached and in_loop is None else None)
                        if in_loop is None and not was_in_loop:
                            before_impact=(vx,vz)
                            car_x,car_z,vx,vz,contact=player_contact(field.cars,car_x,car_y,car_z,vx,vz,car['track'])
                            if contact:
                                speed=vx*fx+vz*fz
                                if impact_cd<=0:
                                    audio.play_effect('crash'); impact_cd=.35
                                    impact=impact_event(car_x,car_y,car_z,car_yaw,math.hypot(vx-before_impact[0],vz-before_impact[1]))
                rivals_visible=field.poses() if field else ghost_pose(ghosts,stage_timer+dt,car_key) if stage_timer>0 or abs(speed)>.2 else ()
                replay.record(car_x, car_y, car_z, car_yaw, pitch_vis, roll_vis,
                              steer_angle, wheel_spin, speed, rpm, gear, brake_lights_on, surface_key, rally_tuned,rivals_visible,impact,field.audio_telemetry() if field else ())

                # Sector splits & Goal arrival check with persistent records.json
                gx, gy, gz = active_route["goal"]
                dist_to_goal = math.hypot(gx - car_x, gz - car_z)
                if split_banner_timer > 0.0:
                    split_banner_timer = max(0.0, split_banner_timer - dt)

                if not goal_reached:
                    if field or abs(speed) > 0.2 or stage_timer > 0.0:
                        stage_timer += dt
                    strict=active_route.get('strict',False)
                    near=nearest_road(stage,car_x,car_z) if strict and in_loop is None and not was_in_loop else None
                    if progress:
                        progress.update(previous_position,(car_x,car_z),near,in_loop is not None or was_in_loop)
                    if strict and stage_timer>0 and in_loop is None and not was_in_loop:
                        outside=near is None or near[-1]>stage['roads'][0]['width']/2+2.5
                        off_course_time=off_course_time+dt if outside else 0.
                        if off_course_time>.75 and not route_invalid:
                            route_invalid=True; split_banner_text='OFF COURSE / UNRANKED'; split_banner_col=(255,100,75); split_banner_timer=3.
                    splits = active_route.get("splits", [])
                    if next_split_idx < len(splits) and not was_in_loop and in_loop is None:
                        spx, _, spz = splits[next_split_idx]
                        gate_idx=next_crossed_gate(active_route['gates'],next_split_idx,previous_position,(car_x,car_z)) if strict else (next_split_idx if math.hypot(spx-car_x,spz-car_z)<22. else None)
                        if gate_idx is not None:
                            if gate_idx>next_split_idx:
                                lap_missed+=gate_idx-next_split_idx; missed_gates+=gate_idx-next_split_idx; route_invalid=True; next_split_idx=gate_idx
                            current_splits.append(stage_timer)
                            prev_rec = records.get(rec_key, {})
                            prev_splits = prev_rec.get("splits", [])
                            if len(current_splits) <= len(prev_splits):
                                delta = stage_timer - prev_splits[len(current_splits)-1]
                                sign = "+" if delta >= 0 else ""
                                split_banner_text = f"SECTOR {next_split_idx + 1}: {stage_timer:.2f}s ({sign}{delta:.2f}s)"
                                split_banner_col = (90, 255, 140) if delta <= 0 else (255, 100, 85)
                            else:
                                split_banner_text = f"SECTOR {next_split_idx + 1}: {stage_timer:.2f}s"
                                split_banner_col = (140, 225, 255)
                            split_banner_timer = 2.6
                            next_split_idx += 1

                    if not active_route.get("free") and stage_timer > 0 and (progress.ready(next_split_idx == len(splits) and lap_missed==0,active_lap) if progress else next_split_idx == len(splits)) and (crossed_gate(active_route["finish_gate"],previous_position,(car_x,car_z)) if strict else dist_to_goal <= active_route.get("radius", 16.0)):
                        if next_split_idx<len(splits):
                            lap_missed+=len(splits)-next_split_idx; missed_gates+=len(splits)-next_split_idx; route_invalid=True; next_split_idx=len(splits)
                        if strict and ((active_route.get("required_jump") and not jump_done) or (active_route.get("required_loop") and not loop_done)): route_invalid=True
                        if active_lap<lap_count:
                            active_lap+=1; next_split_idx=0; lap_missed=0; jump_done=loop_done=False
                            if progress: progress.reset(progress.course.finish)
                            split_banner_text=f"LAP {active_lap}/{lap_count}"; split_banner_col=(255,215,80); split_banner_timer=2.
                        else:
                            goal_reached=True; last_finish_time=stage_timer
                            if field: finish_position=field.position(car_x,car_z,active_lap,next_split_idx,active_route,race_elapsed)
                            g_t,s_t,b_t=active_route.get('medals',(65.,80.,95.))
                            earned_medal=(f'P{finish_position}/{len(field.cars)+1}' if field else 'GOLD' if stage_timer<=g_t else 'SILVER' if stage_timer<=s_t else 'BRONZE' if stage_timer<=b_t else 'FINISHED')
                            prev_best=records.get(rec_key,{}).get('best')
                            eligible=not (mixed_tune or route_invalid or (boost_used and not field)); finish_valid=eligible
                            if eligible and (prev_best is None or stage_timer<prev_best):
                                records[rec_key]={'best':round(stage_timer,2),'splits':[round(x,2) for x in current_splits],'medal':earned_medal}
                                save_records(records)
                                if not field and supports_race(stage,active_route) and race_mode in ('TIME TRIAL','GHOST'):
                                    save_ghost(rec_key,replay.frames,stage_timer)
            audio_start=time.perf_counter()
            audio.update(car["engine_type"], rpm, throttle, speed, surface_key, tuned=rally_tuned)
        audio_ms=(time.perf_counter()-audio_start)*1000
        physics_ms=(time.perf_counter()-frame_start)*1000
        # Render a presentation snapshot, never feed it back into physics or records.
        live_pose=(car_x,car_y,car_z,car_yaw,pitch_vis,roll_vis,steer_angle,wheel_spin)
        live_rivals=rivals_visible
        if not replay.active and not lan_mode:
            alpha=accumulator/STEP
            car_x,car_y,car_z,car_yaw,pitch_vis,roll_vis,steer_angle,wheel_spin=blend_pose(prev_pose,live_pose,alpha)
            rivals_visible=blend_rivals(prev_rivals,live_rivals,alpha)
        dt = frame_dt

        if surface_key in ("rain", "snow"):
            wiper_phase += dt * 4.5
        surf = SURFACES[surface_key]
        gx, gy, gz = active_route["goal"]
        dist_to_goal = math.hypot(gx - car_x, gz - car_z)

        # --- CAMERA SETUP (F1 Cockpit / F2 Chase / F3 TV Broadcast / F4 Heli) ---
        cam_pitch = 0.0
        loop_view = abs(math.remainder(pitch_vis,math.tau))>0.65 and (in_loop is not None or replay.active)
        effective_cam = 2 if cam_mode==1 and loop_view else cam_mode
        fov = 680.0 * W / 1280.0
        if effective_cam == 1:
            cam_x = car_x + math.sin(car_yaw) * 0.25
            cam_y = car_y + 1.40
            cam_z = car_z + math.cos(car_yaw) * 0.25
            cam_yaw = car_yaw
            if stage['id'] in MOUNTAIN_STAGES or stage.get('trail'):
                # Modest view-angle compensation on the new mountain grades.
                cam_pitch=max(-.18,min(.18,-pitch_vis*.60))
        elif effective_cam == 2:
            if loop_view:
                # Stable side-oblique view of the rotating car, avoiding inverted camera flips.
                a=car_yaw
                target=(car_x+9.5*math.cos(a)-5.2*math.sin(a),car_y+3.4,car_z-9.5*math.sin(a)-5.2*math.cos(a))
            else:
                target = (car_x - math.sin(car_yaw) * 7.6, car_y + 3.2, car_z - math.cos(car_yaw) * 7.6)
            if chase_pose is None or math.dist(chase_pose, target) > 25.0:
                chase_pose = target
            else:
                blend = 1. - math.exp(-12. * dt)
                chase_pose = tuple(a + (b-a)*blend for a,b in zip(chase_pose,target))
            cam_x, cam_y, cam_z = chase_pose
            if stage['id'] in MOUNTAIN_STAGES or stage.get('trail'):
                cam_y=max(cam_y,height_at(stage,cam_x,cam_z)+.65)
            cam_yaw = math.atan2(car_x-cam_x, car_z-cam_z)
            cam_pitch = math.atan2(car_y + .9 - cam_y, max(2., math.hypot(car_x-cam_x,car_z-cam_z)))
        elif effective_cam == 3:
            # A single broadcast camera; no extra render pass.
            tv_time=replay.cursor/60 if replay.active else lan_viewer.cursor/60 if lan_mode and lan_viewer is not None else stage_timer if lan_mode else broadcast_time
            tv_dt=dt*abs(replay.rate) if replay.active else dt*abs(lan_viewer.rate) if lan_mode and lan_viewer is not None else 0. if lan_mode and lan_frozen else dt
            shot=director.update(stage,(car_x,car_y,car_z,car_yaw,pitch_vis),rivals_visible,tv_time,tv_dt,replay.active or (lan_mode and lan_viewer is not None),height_at)
            cam_x,cam_y,cam_z=shot.position; cam_yaw,cam_pitch=shot.yaw,shot.pitch; fov=shot.focal*W/1280.; tv_label=shot.name
        else:
            cam_x = car_x + math.sin(heli_angle) * 14.0
            cam_y = car_y + 8.5
            cam_z = car_z + math.cos(heli_angle) * 14.0
            dx_h, dy_h, dz_h = car_x - cam_x, (car_y + 0.8) - cam_y, car_z - cam_z
            cam_yaw = math.atan2(dx_h, dz_h)
            cam_pitch = math.atan2(dy_h, max(4.0, math.hypot(dx_h, dz_h)))

        if effective_cam in (1,2,4) and (stage["id"] in MOUNTAIN_STAGES or stage.get("trail")) and not loop_view:
            # Clearance uses the driveable road as well as coarse ground.
            road_y,_,_,_,_,outside,_=road_info(stage,cam_x,cam_z)
            floor=height_at(stage,cam_x,cam_z)
            if not outside and abs(road_y-car_y)<12: floor=max(floor,road_y)
            if cam_y<floor+.65:
                cam_y=floor+.65
                if effective_cam!=1: cam_pitch=math.atan2(car_y+.9-cam_y,max(2.,math.hypot(car_x-cam_x,car_z-cam_z)))
        spatial_start=time.perf_counter()
        if audio.rival_audio and audio.enabled and not audio.muted:
            tele=lan_telemetry if lan_mode else (frame[16] if frame and len(frame)>16 else ()) if replay.active else (field.audio_telemetry() if field else ())
            listener_velocity=(speed*math.sin(car_yaw),speed*math.cos(car_yaw)) if effective_cam in (1,2) else (0.,0.)
            audio.rival_audio.update(rivals_visible,tele,(cam_x,cam_y,cam_z),cam_yaw,listener_velocity,dt,paused=(replay.active and replay.rate<=0) or (lan_mode and lan_audio_paused))
        spatial_ms=(time.perf_counter()-spatial_start)*1000
        audio_ms+=spatial_ms; physics_ms+=spatial_ms
        impacts=recent_impacts(replay.frames,int(replay.cursor) if replay.active else len(replay.frames)-1)
        if effective_cam in (1,2) and not loop_view:
            dyaw,dpitch=camera_shake(impacts); cam_yaw+=dyaw; cam_pitch+=dpitch
        cos_c, sin_c = math.cos(-cam_yaw), math.sin(-cam_yaw)
        cos_p, sin_p = math.cos(cam_pitch), math.sin(cam_pitch)

        camera_end=time.perf_counter()
        # --- RENDERING ---
        env_surf=SURFACES[surface_override if surface_override_manual else stage["default_surface"]]
        haze_strength=0. if wireframe_only else (.42 if stage["default_surface"]=="snow" else .30 if stage["id"]=="moraca" else 0.)
        sky=env_surf["sky"]
        screen.fill((12,22,32) if wireframe_only==1 else env_surf["sky"])
        horizon_y = int(H * 0.44 + math.tan(cam_pitch) * fov)
        horizon_y = max(40, min(H - 60, horizon_y))
        pygame.draw.rect(screen, tuple(v//3 for v in env_surf["ground"]) if wireframe_only==1 else env_surf["ground"], (0, horizon_y, W, H - horizon_y))

        # Horizon Mountain Ranges
        m_scale = stage.get("mountain_scale", 1.2)
        for layer, (a1, a2, freq, lift) in enumerate([
            (26 * m_scale, 16 * m_scale, 2.5, 16 * m_scale),
            (14 * m_scale, 9 * m_scale, 5.0, 6 * m_scale),
        ]):
            r_pts = []
            for sx_i in range(0, W + 32, 32):
                ang = cam_yaw + ((sx_i - W * 0.5) / W) * 1.5 + layer * 0.6
                hv = lift + a1 * math.sin(ang * freq) + a2 * math.cos(ang * freq * 2.1)
                r_pts.append((sx_i, horizon_y - max(2.0, hv)))
            if len(r_pts) >= 2:
                if not wireframe_only:
                    poly = [(0, horizon_y)] + r_pts + [(W, horizon_y)]
                    pygame.draw.polygon(screen, haze_color(env_surf["hill"],sky,355.,haze_strength*(1 if layer==0 else .65)), poly)
                pygame.draw.lines(screen, (220, 232, 245) if surface_key == "snow" else (40, 56, 72), False, r_pts, 2)

        cx, cy = W * 0.5, H * 0.44
        high_detail = menu_state["detail"] == "HIGH"
        view_dist = 460.0 if high_detail else 280.0

        sin_yaw,cos_yaw=-sin_c,cos_c
        # 1. Cached coarse heightfield with pre-cut mountain road corridors.
        corridor=stage.get('mountain_corridor',False)
        scene_draw=ScenePainter(pygame.draw,corridor)
        cut_cells=stage.get('_corridor_cells',{})
        cut_projection={}
        def ground_projection(cp):
            x,y,z=cp
            return (cp,clip_code(cp,fov,cx,cy,H-cy),(cx+x*fov/z,cy-y*fov/z) if z>=NEAR_Z else None)
        def cut_point(p):
            try:return cut_projection[p]
            except KeyError:
                cp=world_to_cam(*p,cam_x,cam_y,cam_z,cos_c,sin_c,cos_p,sin_p)
                result=cut_projection[p]=ground_projection(cp)
                return result
        terrain_draws=[]; radius=13 if high_detail else 8
        ci,cj=math.floor(cam_x/CELL),math.floor(cam_z/CELL)
        projected={}; terrain_rejected=0
        def terrain_point(i,j):
            key=(i,j)
            if key not in projected:
                p=world_to_cam(i*CELL,vertex(stage,i,j)-.12,j*CELL,cam_x,cam_y,cam_z,cos_c,sin_c,cos_p,sin_p)
                projected[key]=ground_projection(p)
            return projected[key]
        for i in range(ci-radius,ci+radius+1):
            for j in range(cj-radius,cj+radius+1):
                dx,dz=(i+.5)*CELL-cam_x,(j+.5)*CELL-cam_z
                depth=dx*sin_yaw+dz*cos_yaw
                lateral=dx*cos_yaw-dz*sin_yaw
                if depth < -CELL*1.5 or abs(lateral)>max(0,depth)*1.3+CELL*2 or dx*dx+dz*dz>(radius*CELL)**2: continue
                cut=cut_cells.get((i,j))
                if cut is None:
                    pa=terrain_point(i,j); pb=terrain_point(i+1,j)
                    pc=terrain_point(i,j+1); pd=terrain_point(i+1,j+1)
                    a,ca,_=pa; b,cb,_=pb; c,ccode,_=pc; d,cd,_=pd
                    reject1=ca&cb&ccode; reject2=cd&ccode&cb
                    terrain_rejected+=bool(reject1)+bool(reject2)
                    if reject1 and reject2: continue
                elif not cut: continue
                color_cache=stage['_terrain_colors']; color_key=(i,j,env_surf['ground'])
                colors=color_cache.get(color_key)
                if colors is None:
                    base=(64,128,161) if coast_water(stage,(i+.5)*CELL,(j+.5)*CELL) else env_surf['ground']
                    channel=stage.get('bridge_channel')
                    if channel and abs((i+.5)*CELL-channel[0])<channel[2] and abs((j+.5)*CELL-channel[1])<channel[3]: base=(69,123,145)
                    zone=stage.get("water_zone")
                    if zone and (((i+.5)*CELL-zone[0])/zone[2])**2+(((j+.5)*CELL-zone[1])/zone[3])**2<1: base=(65,129,144)
                    if stage.get("river"):
                        rd=river_distance(stage,(i+.5)*CELL,(j+.5)*CELL)
                        if rd<stage["river"][2]: base=(57,123,139)
                        elif rd>105: base=(123,129,116)
                    tint=((i*73+j*37)%17)-8
                    colors=tuple(tuple(max(0,min(255,v+tint+k*5)) for v in base) for k in (0,1))
                    if len(color_cache)>=16000: color_cache.clear()
                    color_cache[color_key]=colors
                if cut is not None:
                    for face,tint_index in cut:
                        points=tuple(map(cut_point,face)); code=31
                        for _,c_code,_ in points: code &= c_code
                        if code: continue
                        terrain_draws.append((sum(p[0][2] for p in points)/len(points),points,colors[tint_index]))
                else:
                    if not reject1: terrain_draws.append(((a[2]+b[2]+c[2])/3,(pa,pb,pc),colors[0]))
                    if not reject2: terrain_draws.append(((d[2]+c[2]+b[2])/3,(pd,pc,pb),colors[1]))
        if not corridor: terrain_draws.sort(key=lambda item:item[0],reverse=True)
        for depth,tri,col in terrain_draws:
            scene_draw.depth=depth
            if haze_strength: col=haze_color(col,sky,depth,haze_strength)
            poly=[p[2] for p in tri]
            if None in poly: poly=clip_poly([p[0] for p in tri],fov,cx,cy)
            if len(poly)>=3: scene_draw.polygon(screen,tuple(v//3 for v in col) if wireframe_only==1 else col,poly,1 if wireframe_only==2 else 0)

        # Off-road mud shares the exact clipped terrain boundary used by physics.
        if not surface_override_manual and wireframe_only!=2:
            for patch in stage.get('_mud_patches',[]):
                if (patch[0][0]-cam_x)**2+(patch[0][2]-cam_z)**2>view_dist**2: continue
                patch_cam=[world_to_cam(*p,cam_x,cam_y,cam_z,cos_c,sin_c,cos_p,sin_p) for p in patch]
                poly=clip_poly(patch_cam,fov,cx,cy)
                if corridor: scene_draw.depth=sum(p[2] for p in patch_cam)/len(patch_cam)-.01
                if len(poly)>=3: scene_draw.polygon(screen,(105,66,40) if not wireframe_only else (59,43,32),poly)

        terrain_end=time.perf_counter()
        # 2. Road segments sorted by camera depth (approximate painter, not a depth buffer).
        # For cameras above the bridge, paint the supports and underside before
        # the opaque road deck, so they cannot overwrite it in the painter.
        bridge_under=[]
        for prop in stage['scenery']:
            if 'bridge_spec' not in prop or cam_y<prop['bridge_spec'][2] or (prop['x']-cam_x)**2+(prop['z']-cam_z)**2>(view_dist+prop['radius'])**2: continue
            bridge_under.extend(prop['bridge_piers'])
            for face,col in prop['bridge_shell']:
                n=face_normal(*face[:3]); q=face[0]
                if wireframe_only==2 or sum(v*d for v,d in zip(n,(cam_x-q[0],cam_y-q[1],cam_z-q[2])))>0: bridge_under.append((face,col))
        draw_static_faces(screen,bridge_under,cam_x,cam_y,cam_z,cos_c,sin_c,cos_p,sin_p,fov,cx,cy,wireframe_only,painter=scene_draw if corridor else None)
        road_draws = []
        road_occluders=RoadOccluders(fov,cx,cy)
        road_projection=ProjectionCache(lambda p: world_to_cam(*p,cam_x,cam_y,cam_z,cos_c,sin_c,cos_p,sin_p))
        for center,rad,native,geometry,deck,wet_deck,planes,shoulders in stage['_render_segments']:
            mx,my,mz=center; dx,dz=mx-cam_x,mz-cam_z
            d2=dx*dx+dz*dz
            if d2>view_dist**2 or dx*sin_yaw+dz*cos_yaw<-45: continue
            far_ground=(stage["id"] in MOUNTAIN_STAGES or stage.get('banked_road')) and not geometry[1] and native!="water" and not ordinary_road_visible(d2,rad,radius*CELL)
            if far_ground and (not corridor or d2>(radius*CELL+rad+CELL)**2): continue
            cc=world_to_cam(*center,cam_x,cam_y,cam_z,cos_c,sin_c,cos_p,sin_p)
            if not sphere_visible(cc,rad,fov,cx,cy,H-cy): continue
            key=surface_override if surface_override_manual else native
            # Ordinary roads have a top face; preserve bridge/water special rendering.
            underside=wireframe_only!=2 and not geometry[1] and key!='water' and not deck_visible(planes,(cam_x,cam_y,cam_z))
            if underside and not corridor: continue
            road_draws.append((cc[2],d2,*geometry,SURFACES[key],wet_deck if key=='water' else deck,shoulders,corridor and (underside or far_ground)))

        if not corridor: road_draws.sort(key=lambda item: item[0], reverse=True)
        for depth,road_d2, i, bridge_deck, x1, y1, z1, x2, y2, z2, (nx,nz), (nx2,nz2), r_surf, deck, shoulders, ground_only in road_draws:
            scene_draw.depth=depth
            road_depth=math.sqrt(road_d2) if haze_strength else 0.
            water_segment=r_surf is SURFACES['water']
            if water_segment: y1=y2=stage['trail_water'][-1]
            c_l1,c_r1,c_r2,c_l2=map(road_projection,deck)
            edge_col=haze_color(r_surf['road_edge'],sky,road_depth,haze_strength) if haze_strength else r_surf['road_edge']

            if shoulders and (wireframe_only==0 or corridor):
                shoulder_col=(181,197,210) if r_surf is SURFACES['snow'] else (156,142,111)
                shoulder_col=haze_color(shoulder_col,sky,road_depth,haze_strength) if haze_strength else shoulder_col
                for ribbon in shoulders:
                    poly=clip_poly(list(map(road_projection,ribbon)),fov,cx,cy)
                    if len(poly)>=3: scene_draw.polygon(screen,shoulder_col if not wireframe_only else (50,58,51),poly,1 if wireframe_only==2 else 0)
            elif high_detail and not wireframe_only and not is_trail:
                shoulder = [(x1-nx*1.25,y1+.015,z1-nz*1.25),(x1+nx*1.25,y1+.015,z1+nz*1.25),
                            (x2+nx2*1.25,y2+.015,z2+nz2*1.25),(x2-nx2*1.25,y2+.015,z2-nz2*1.25)]
                spoly = clip_poly([world_to_cam(*p,cam_x,cam_y,cam_z,cos_c,sin_c,cos_p,sin_p) for p in shoulder],fov,cx,cy)
                if len(spoly)>=3:
                    shoulder_col=(156,142,111) if surface_key != 'snow' else (181,197,210)
                    scene_draw.polygon(screen,haze_color(shoulder_col,sky,road_depth,haze_strength) if haze_strength else shoulder_col,spoly)
            if ground_only:
                poly=clip_poly([road_projection((p[0],p[1]-.16,p[2])) for p in deck],fov,cx,cy)
                # Same deck footprint, but no asphalt/markings seen from below.
                if len(poly)>=3: scene_draw.polygon(screen,env_surf['ground'] if not wireframe_only else (44,56,47),poly,1 if wireframe_only==2 else 0)
                continue
            if not wireframe_only or (wireframe_only==1 and (bridge_deck or is_trail or corridor)):
                quad = clip_poly([c_l1, c_r1, c_r2, c_l2], fov, cx, cy)
                if len(quad) >= 3:
                    if not wireframe_only and not water_segment:
                        road_occluders.add((c_l1,c_r1,c_r2,c_l2))
                    scene_draw.polygon(screen, (haze_color(r_surf["road_fill"],sky,road_depth,haze_strength) if haze_strength else r_surf["road_fill"]) if not wireframe_only else (30,39,46), quad)

            if stage.get('banked_road') and abs(deck[0][1]-deck[1][1])>.12:
                edge_col=(232,225,208) if i%2==0 else (190,65,52)
            ll = clip_line(c_l1, c_l2, fov, cx, cy)
            if ll:
                scene_draw.line(screen, edge_col, ll[0], ll[1], 2)
            rl = clip_line(c_r1, c_r2, fov, cx, cy)
            if rl:
                scene_draw.line(screen, edge_col, rl[0], rl[1], 2)
            if r_surf is SURFACES['mud'] or r_surf is SURFACES['snow'] or r_surf is SURFACES['rain']:
                for k in (-.42,.42):
                    line=clip_line(world_to_cam(x1+nx*k,y1+.075,z1+nz*k,cam_x,cam_y,cam_z,cos_c,sin_c,cos_p,sin_p),world_to_cam(x2+nx2*k,y2+.075,z2+nz2*k,cam_x,cam_y,cam_z,cos_c,sin_c,cos_p,sin_p),fov,cx,cy)
                    if line: scene_draw.line(screen,(54,34,23) if r_surf is SURFACES['mud'] else r_surf['road_edge'],line[0],line[1],max(1,min(8,int(fov/max(3,c_l1[2])*.18))))
            if water_segment:
                # Subtle transverse water ripples, no centerline painted on the ford.
                if i%2==0:
                    line=clip_line(world_to_cam(x1-nx*.78,y1+.07,z1-nz*.78,cam_x,cam_y,cam_z,cos_c,sin_c,cos_p,sin_p),world_to_cam(x1+nx*.78,y1+.07,z1+nz*.78,cam_x,cam_y,cam_z,cos_c,sin_c,cos_p,sin_p),fov,cx,cy)
                    if line: scene_draw.line(screen,(113,173,190),*line,1)
                continue
            if active_route.get('strict') and i%5==0:
                # Two yellow strokes point along the designated course.
                mx,mz=(x1+x2)/2,(z1+z2)/2; my=(y1+y2)/2+.09
                ahead=world_to_cam(mx,my,mz,cam_x,cam_y,cam_z,cos_c,sin_c,cos_p,sin_p)
                for sign in (-1,1):
                    tail_y=(y1*.75+y2*.25+.09+sign*.30*((deck[1][1]-deck[0][1])*.75+(deck[2][1]-deck[3][1])*.25)*.5) if stage.get('banked_road') else my
                    tail=world_to_cam(mx-(x2-x1)*.25+nx*sign*.30,tail_y,mz-(z2-z1)*.25+nz*sign*.30,cam_x,cam_y,cam_z,cos_c,sin_c,cos_p,sin_p)
                    line=clip_line(tail,ahead,fov,cx,cy)
                    if line: scene_draw.line(screen,(250,204,82),line[0],line[1],2)
            if i % 2 == 0:
                ml = clip_line(
                    world_to_cam(x1, y1 + 0.06, z1, cam_x, cam_y, cam_z, cos_c, sin_c, cos_p, sin_p),
                    world_to_cam(x2, y2 + 0.06, z2, cam_x, cam_y, cam_z, cos_c, sin_c, cos_p, sin_p),
                    fov, cx, cy,
                )
                if ml:
                    scene_draw.line(screen, haze_color(r_surf["road_center"],sky,road_depth,haze_strength) if haze_strength else r_surf["road_center"], ml[0], ml[1], 2)

        # Paint transverse start/finish stripes in world space.
        if active_route.get('strict'):
            for point,gate in ((active_route['start'],stage['start_gate']),(active_route['goal'],active_route['finish_gate'])):
                x,y,z=point; _,_,dx,dz,w=gate; w-=1.5
                if (x-cam_x)**2+(z-cam_z)**2>view_dist**2: continue
                scene_draw.depth=world_to_cam(x,y,z,cam_x,cam_y,cam_z,cos_c,sin_c,cos_p,sin_p)[2]-.05
                for row in range(2):
                    for k in range(10):
                        a=-w+2*w*k/10; b=-w+2*w*(k+1)/10
                        p=[(x+dx*t-dz*u,y+.12,z+dz*t+dx*u) for t,u in ((row*.6-.6,a),(row*.6-.6,b),(row*.6,b),(row*.6,a))]
                        poly=clip_poly([world_to_cam(*v,cam_x,cam_y,cam_z,cos_c,sin_c,cos_p,sin_p) for v in p],fov,cx,cy)
                        if len(poly)>=3: scene_draw.polygon(screen,(220,222,217) if (k+row)%2 else (30,35,40),poly)

        road_end=time.perf_counter()
        # 3. Scenery Props (Sorted Farthest to Nearest)
        prop_draws = []
        for prop,bound in zip(stage["scenery"],stage["_prop_bounds"]):
            px_p = prop.get("x", prop.get("x1", 0.0))
            pz_p = prop.get("z", prop.get("z1", 0.0))
            d2 = (px_p - cam_x) ** 2 + (pz_p - cam_z) ** 2
            if d2 < (view_dist+prop.get("radius",0)) ** 2:
                if wireframe_only!=2 and not supported_prop(prop,bound,(cam_x,cam_y,cam_z),radius*CELL): continue
                bound_cam=world_to_cam(*bound[0],cam_x,cam_y,cam_z,cos_c,sin_c,cos_p,sin_p) if bound else None
                if bound and not sphere_visible(bound_cam,bound[1],fov,cx,cy,H-cy): continue
                if prop['type'] in GROUNDED_TYPES and wireframe_only!=2:
                    if terrain_occludes(stage,(cam_x,cam_y,cam_z),bound,radius*CELL): continue
                    if not wireframe_only and bound_cam is not None and road_occluders.hides(bound_cam,bound[1]): continue
                depth=(bound_cam[2] if bound_cam is not None else world_to_cam(px_p,prop.get('y',0.),pz_p,cam_x,cam_y,cam_z,cos_c,sin_c,cos_p,sin_p)[2]) if corridor else (px_p-cam_x)*sin_yaw+(pz_p-cam_z)*cos_yaw
                prop_draws.append((depth,d2,prop))
        if not corridor: prop_draws.sort(key=lambda item: item[0], reverse=True)

        landmark_faces=[]
        for depth,prop_d2, prop in prop_draws:
            scene_draw.depth=depth
            pt = prop["type"]
            if pt == "gate":
                y0, yh = prop["y"], prop["y"] + 5.2
                p1 = world_to_cam(prop["x1"], y0, prop["z1"], cam_x, cam_y, cam_z, cos_c, sin_c, cos_p, sin_p)
                p2 = world_to_cam(prop["x1"], yh, prop["z1"], cam_x, cam_y, cam_z, cos_c, sin_c, cos_p, sin_p)
                p3 = world_to_cam(prop["x2"], yh, prop["z2"], cam_x, cam_y, cam_z, cos_c, sin_c, cos_p, sin_p)
                p4 = world_to_cam(prop["x2"], y0, prop["z2"], cam_x, cam_y, cam_z, cos_c, sin_c, cos_p, sin_p)
                for a, b, col_g in ((p1, p2, (240, 75, 55)), (p4, p3, (240, 75, 55)), (p2, p3, (255, 220, 75))):
                    seg = clip_line(a, b, fov, cx, cy)
                    if seg:
                        scene_draw.line(screen, col_g, seg[0], seg[1], 4)
            elif pt == 'structure':
                landmark_faces.extend(prop.get('faces_far',prop['faces']) if prop_d2>160**2 else prop['faces'])
                if 'bridge_spec' in prop and cam_y<prop['bridge_spec'][2]:
                    landmark_faces.extend(prop['bridge_piers'])
                    for face,col in prop['bridge_shell']:
                        n=face_normal(*face[:3]); q=face[0]
                        if wireframe_only==2 or sum(v*d for v,d in zip(n,(cam_x-q[0],cam_y-q[1],cam_z-q[2])))>0: landmark_faces.append((face,col))
            elif pt == 'marker':
                a=world_to_cam(prop['x'],prop['y'],prop['z'],cam_x,cam_y,cam_z,cos_c,sin_c,cos_p,sin_p)
                b=world_to_cam(prop['x'],prop['y']+.85,prop['z'],cam_x,cam_y,cam_z,cos_c,sin_c,cos_p,sin_p)
                line=clip_line(a,b,fov,cx,cy)
                if line: scene_draw.line(screen,(244,217,143),line[0],line[1],max(1,min(5,int(fov/max(3,b[2])*.10))))
            elif pt == 'turn_sign':
                if prop_d2<=140**2 and ((cam_x-prop['x'])*prop['dx']+(cam_z-prop['z'])*prop['dz'])<0:
                    for points,col in sign_faces(prop):
                        poly=clip_poly([world_to_cam(*v,cam_x,cam_y,cam_z,cos_c,sin_c,cos_p,sin_p) for v in points],fov,cx,cy)
                        if len(poly)>=3: scene_draw.polygon(screen,col,poly,1 if wireframe_only==2 else 0)
            elif pt == "chevron":
                s1 = clip_line(
                    world_to_cam(prop["x"], prop["y"], prop["z"], cam_x, cam_y, cam_z, cos_c, sin_c, cos_p, sin_p),
                    world_to_cam(prop["x"], prop["y"] + 1.4, prop["z"], cam_x, cam_y, cam_z, cos_c, sin_c, cos_p, sin_p),
                    fov, cx, cy,
                )
                if s1:
                    scene_draw.line(screen, (255, 70, 55), s1[0], s1[1], 3)
            elif pt in ('rock','cone'):
                tx,ty,tz,r,h=prop['x'],prop['y'],prop['z'],prop['r'],prop['h']
                for k in range(5):
                    a,b=k*math.tau/5,(k+1)*math.tau/5
                    verts=[(tx+r*math.cos(a),ty,tz+r*math.sin(a)),(tx+r*math.cos(b),ty,tz+r*math.sin(b)),(tx+.15*r,ty+h,tz)]
                    rock_cam=[world_to_cam(*v,cam_x,cam_y,cam_z,cos_c,sin_c,cos_p,sin_p) for v in verts]
                    poly=clip_poly(rock_cam,fov,cx,cy)
                    if corridor: scene_draw.depth=(rock_cam[0][2]+rock_cam[1][2]+rock_cam[2][2])/3
                    if len(poly)>=3: scene_draw.polygon(screen,(234-k*8,119-k*5,33) if pt=='cone' else (119+k*9,115+k*8,103+k*8),poly,1 if wireframe_only else 0)
            elif pt in ("barn", "chalet", "apartment", "villa", "campus_building", "lighthouse"):
                wall_c = {
                    "barn": (165, 54, 46),
                    "chalet": (158, 118, 76),
                    "apartment": (182, 188, 196),
                    "villa": (228, 206, 174),
                    "campus_building": (232, 128, 42),
                    "lighthouse": (240, 244, 250),
                }[pt]
                roof_c = (65, 170, 95) if pt == "campus_building" else ((220, 65, 55) if pt == "lighthouse" else (88, 72, 62))
                draw_solid_box(
                    screen, prop["x"], prop["y"], prop["z"],
                    prop.get("w", 4.5), prop.get("d", 4.5), prop["h"],
                    wall_c, roof_c, cam_x, cam_y, cam_z, cos_c, sin_c, cos_p, sin_p, fov, cx, cy, wireframe_only, painter=scene_draw if corridor else None
                )
            elif pt == "bridge_pylon":
                sw = prop["span_w"]
                for sx in (-sw * 0.5, sw * 0.5):
                    draw_solid_box(screen, prop["x"] + sx, prop["y"], prop["z"], 2.4, 2.4, prop["h"],
                                   (225, 232, 240), (240, 245, 250), cam_x, cam_y, cam_z, cos_c, sin_c, cos_p, sin_p, fov, cx, cy, wireframe_only,painter=scene_draw if corridor else None)
            elif pt == "spruce":
                tx, ty, tz, th, tr = prop["x"], prop["y"], prop["z"], prop["h"], prop["r"]
                t_col = (88, 126, 117) if stage["default_surface"] == "snow" else (38, 108, 56)
                if haze_strength: t_col=haze_color(t_col,sky,math.sqrt(prop_d2),haze_strength)
                if corridor:
                    dark=tuple(int(c*.78) for c in t_col)
                    for face,plane,light in stage['_spruce_meshes'][id(prop)]:
                        if wireframe_only!=2 and not face_facing(plane,(cam_x,cam_y,cam_z)): continue
                        landmark_faces.append((face,t_col if light else dark))
                    trunk=clip_line(world_to_cam(tx,ty,tz,cam_x,cam_y,cam_z,cos_c,sin_c,cos_p,sin_p),world_to_cam(tx,ty+th*.28,tz,cam_x,cam_y,cam_z,cos_c,sin_c,cos_p,sin_p),fov,cx,cy)
                    if trunk: scene_draw.line(screen,(99,76,48),*trunk,2)
                    continue
                apex = world_to_cam(tx, ty + th, tz, cam_x, cam_y, cam_z, cos_c, sin_c, cos_p, sin_p)
                b_l = world_to_cam(tx - tr, ty + th * 0.22, tz, cam_x, cam_y, cam_z, cos_c, sin_c, cos_p, sin_p)
                b_r = world_to_cam(tx + tr, ty + th * 0.22, tz, cam_x, cam_y, cam_z, cos_c, sin_c, cos_p, sin_p)
                poly = clip_poly([b_l, b_r, apex], fov, cx, cy)
                if len(poly) >= 3:
                    if not wireframe_only:
                        scene_draw.polygon(screen, t_col, poly)
                    scene_draw.polygon(screen, (24, 52, 32) if not wireframe_only else t_col, poly, 1)
                if high_detail and (tx-cam_x)**2+(tz-cam_z)**2 < 150**2:
                    trunk = clip_line(world_to_cam(tx,ty,tz,cam_x,cam_y,cam_z,cos_c,sin_c,cos_p,sin_p),world_to_cam(tx,ty+th*.32,tz,cam_x,cam_y,cam_z,cos_c,sin_c,cos_p,sin_p),fov,cx,cy)
                    if trunk: scene_draw.line(screen,(99,76,48),*trunk,3)
                    for height, radius in ((.20,1.),(.43,.77)):
                        for angle in (0.,math.pi/2):
                            dx,dz=math.cos(angle)*tr*radius,math.sin(angle)*tr*radius
                            tri=[(tx-dx,ty+th*height,tz-dz),(tx+dx,ty+th*height,tz+dz),(tx,ty+th*min(1.,height+.58),tz)]
                            poly=clip_poly([world_to_cam(*p,cam_x,cam_y,cam_z,cos_c,sin_c,cos_p,sin_p) for p in tri],fov,cx,cy)
                            if len(poly)>=3:
                                col=t_col if angle==0 else tuple(int(c*.78) for c in t_col)
                                scene_draw.polygon(screen,col,poly,1 if wireframe_only else 0)

            elif pt == "palm":
                tx, ty, tz, th = prop["x"], prop["y"], prop["z"], prop["h"]
                top = world_to_cam(tx + 0.4, ty + th, tz, cam_x, cam_y, cam_z, cos_c, sin_c, cos_p, sin_p)
                tr_l = clip_line(world_to_cam(tx, ty, tz, cam_x, cam_y, cam_z, cos_c, sin_c, cos_p, sin_p), top, fov, cx, cy)
                if tr_l:
                    scene_draw.line(screen, (145, 108, 68), tr_l[0], tr_l[1], 3)
                for af in (0.0, 1.3, 2.6, 3.9, 5.2):
                    fe = world_to_cam(tx + 0.4 + math.cos(af) * 2.5, ty + th - 0.6, tz + math.sin(af) * 2.5, cam_x, cam_y, cam_z, cos_c, sin_c, cos_p, sin_p)
                    fl = clip_line(top, fe, fov, cx, cy)
                    if fl:
                        scene_draw.line(screen, (52, 168, 86), fl[0], fl[1], 2)

        # 3b. Stunts Jump Ramps & Vertical Loops
        for rp in stage.get("ramps", []):
            center,extent=rp["bound"]
            if (center[0]-cam_x)**2+(center[2]-cam_z)**2 > (view_dist+extent)**2: continue
            if not sphere_visible(world_to_cam(*center,cam_x,cam_y,cam_z,cos_c,sin_c,cos_p,sin_p),extent,fov,cx,cy,H-cy): continue
            for face,col in rp['faces']:
                normal=face_normal(*face[:3]); p=face[0]
                if wireframe_only==2 or sum(n*d for n,d in zip(normal,(cam_x-p[0],cam_y-p[1],cam_z-p[2])))>0: landmark_faces.append((face,col))
        for lp in stage.get("loops", []):
            center,extent=lp["bound"]
            if (center[0]-cam_x)**2+(center[2]-cam_z)**2 > (view_dist+extent)**2: continue
            if not sphere_visible(world_to_cam(*center,cam_x,cam_y,cam_z,cos_c,sin_c,cos_p,sin_p),extent,fov,cx,cy,H-cy): continue
            landmark_faces.extend(lp['faces_far'] if (lp['x']-cam_x)**2+(lp['z']-cam_z)**2>150**2 else lp['faces'])
        draw_static_faces(screen,landmark_faces,cam_x,cam_y,cam_z,cos_c,sin_c,cos_p,sin_p,fov,cx,cy,wireframe_only,painter=scene_draw if corridor else None)
        scene_draw.flush()

        # 4. Destination Beacon Ring
        pulse_r = active_route.get("radius", 16.0) * (0.88 + 0.12 * math.sin(pulse_phase))
        beacon_col = (70, 245, 130) if not goal_reached else (255, 215, 65)
        r_pts = [world_to_cam(gx + math.cos(k / 16 * math.tau) * pulse_r, gy + 0.15, gz + math.sin(k / 16 * math.tau) * pulse_r,
                              cam_x, cam_y, cam_z, cos_c, sin_c, cos_p, sin_p) for k in range(16)]
        for k in range(0 if active_route.get("free") else 16):
            seg = clip_line(r_pts[k], r_pts[(k + 1) % 16], fov, cx, cy)
            if seg:
                pygame.draw.line(screen, beacon_col, seg[0], seg[1], 3)

        if surface_key!='water' and effective_cam != 1 and not wireframe_only and (replay.active or in_loop is None) and abs(pitch_vis) < 1.5:
            shadow_y = sample_road_info(car_x, car_z, stage)[0]
            for rp in stage.get('ramps', []):
                sample=ramp_sample(rp,car_x,car_z)
                if sample: shadow_y=sample[0]
            sh = [local_to_world_car(math.cos(a*math.tau/12)*car['track']*.67, .09,
                    math.sin(a*math.tau/12)*car['wheelbase']*.85, car_x, shadow_y, car_z,car_yaw,0.,0.) for a in range(12)]
            sp = clip_poly([world_to_cam(*p,cam_x,cam_y,cam_z,cos_c,sin_c,cos_p,sin_p) for p in sh],fov,cx,cy)
            if len(sp)>=3: pygame.draw.polygon(screen,(45,48,42),sp)

        # Short tyre traces reconstructed from the replay ring, bounded per frame.
        if high_detail and not wireframe_only and len(replay.frames)>12:
            cursor=int(replay.cursor) if replay.active else len(replay.frames)-1
            for offset in range(8,170,8):
                idx=cursor-offset
                if idx<1: break
                fa,fb=replay.frames[idx-1],replay.frames[idx]
                dx,dz=fb[0]-fa[0],fb[2]-fa[2]
                if abs(dx*math.cos(fb[3])-dz*math.sin(fb[3]))<.045 or abs(fb[1]-fa[1])>.15: continue
                for side in (-1,1):
                    ox,oz=math.cos(fb[3])*side*car['track']/2,-math.sin(fb[3])*side*car['track']/2
                    a=world_to_cam(fa[0]+ox,fa[1]+.08,fa[2]+oz,cam_x,cam_y,cam_z,cos_c,sin_c,cos_p,sin_p)
                    b=world_to_cam(fb[0]+ox,fb[1]+.08,fb[2]+oz,cam_x,cam_y,cam_z,cos_c,sin_c,cos_p,sin_p)
                    seg=clip_line(a,b,fov,cx,cy)
                    if seg: pygame.draw.line(screen,(48,46,41),*seg,2)
        # Small, translucent cached sprites; deterministic in forward and replay modes.
        if high_detail and not wireframe_only and len(replay.frames)>8:
            cursor=int(replay.cursor) if replay.active else len(replay.frames)-1
            for offset in range(64,5,-6):
                idx=cursor-offset
                if idx<0: continue
                fr=replay.frames[idx]; age=offset/60
                if abs(fr[1]-car_y)>5: continue
                for x,y,z,opacity in spray_samples(fr,idx,age):
                    pos=world_to_cam(x,y,z,cam_x,cam_y,cam_z,cos_c,sin_c,cos_p,sin_p)
                    if pos[2]<NEAR_Z: continue
                    px,py=cam_to_screen(*pos,fov,cx,cy)
                    size=min((3,5,7,9,12),key=lambda q:abs(q-fov*(.10+age*.10)/pos[2]))
                    if -size<px<W+size and -size<py<H+size:
                        sprite=spray_sprites[fr[12],size,max(1,min(3,int(opacity*3+.5)))]
                        screen.blit(sprite,(int(px-size/2),int(py-size/2)))
        scenery_end=time.perf_counter()
        # 5. Shared car render queue (player, AI and ghost); cockpit still shows opponents.
        render_polys=[]
        actors=list(rivals_visible)
        if effective_cam!=1:
            actors.append((car_key,car_x,car_y,car_z,car_yaw,pitch_vis,roll_vis,steer_angle,wheel_spin,brake_lights_on,False))
        for actor_idx,(key,rx,ry,rz,ryaw,rpitch,rroll,rsteer,rspin,rbrake,is_ghost) in enumerate(actors):
            d2=(rx-cam_x)**2+(ry-cam_y)**2+(rz-cam_z)**2
            if d2>min(view_dist,190.)**2: continue
            cv=world_to_cam(rx,ry+1,rz,cam_x,cam_y,cam_z,cos_c,sin_c,cos_p,sin_p)
            if cv[2]<-5 or abs(cv[0])>max(5.,cv[2]*W/fov*.7+5): continue
            model=VEHICLES[key]; pal=model['palette']
            if not sphere_visible(cv,3.5,fov,cx,cy,H-cy): continue
            player=(effective_cam!=1 and actor_idx==len(actors)-1)
            lod_key=(actor_idx,key,is_ghost,player,high_detail)
            level=0 if player else lod_level(fov*model['track']/max(1.,cv[2]),high_detail,lod_state.get(lod_key))
            lod_state[lod_key]=level
            vehicle_high=high_detail and d2<65**2 and level==0
            # Reuse transformed shared vertices and trigonometry within this frame.
            transform = car_transform(rx, ry, rz, ryaw, rpitch, rroll)
            if level: mesh,masks=simple_models[key]
            else:
                mesh = model['faces'] + model['detail_faces'] if vehicle_high else model['low_faces']
                masks = model['wire_high'] if vehicle_high else model['wire_low']
            transformed={}
            def cached_transform(v):
                if v not in transformed: transformed[v]=transform(v)
                return transformed[v]
            water_clip=(is_trail and wireframe_only!=2 and trail_model.water_depth(stage,rx,rz,ry)>0)
            for face_idx,(f_local, mat) in enumerate(mesh):
                f_world = [cached_transform(v) for v in f_local]
                n_w = face_normal(f_world[0], f_world[1], f_world[2])
                to_cam = (cam_x - f_world[0][0], cam_y - f_world[0][1], cam_z - f_world[0][2])
                if wireframe_only != 2 and (n_w[0] * to_cam[0] + n_w[1] * to_cam[1] + n_w[2] * to_cam[2] <= 0.0):
                    continue
                if water_clip:
                    f_world=trail_model.clip_above(f_world,stage['trail_water'][-1]+.04)
                    if len(f_world)<3: continue
                f_cam = [world_to_cam(*p, cam_x, cam_y, cam_z, cos_c, sin_c, cos_p, sin_p) for p in f_world]
                avg_z = sum(p[2] for p in f_cam) / len(f_cam)
                base_col = (255, 45, 45) if (mat == "taillight" and rbrake) else pal.get(mat, pal["body"])
                if is_ghost: base_col=(105,190,220)
                col = shade_color(base_col, n_w, flat_bright=(mat in ("headlight", "taillight", "signal")))
                render_polys.append((avg_z, f_cam, col, pal["edge"], tuple(range(len(f_cam))) if water_clip else masks[face_idx], is_ghost))

            # 4 Chunky Solid Wheels
            hw, hz = model["track"] * 0.5, model["wheelbase"] * 0.5
            for wx_o, wz_o, is_f in ((-hw, hz, True), (hw, hz, True), (-hw, -hz, False), (hw, -hz, False)):
                for w_poly, w_mat in build_wheel_polys(wx_o, model["wheel_r"], wz_o, model["wheel_r"], model["wheel_w"],
                                                       rsteer if is_f else 0.0, rspin if level<2 else 0., sides=12 if vehicle_high else 8 if level==0 else 6):
                    if level==2 and w_mat=="hub": continue
                    fw = [transform(v) for v in w_poly]
                    if wireframe_only != 2:
                        normal = face_normal(fw[0],fw[1],fw[2])
                        if sum(n*(c-v) for n,c,v in zip(normal,(cam_x,cam_y,cam_z),fw[0])) <= 0: continue
                    if water_clip:
                        fw=trail_model.clip_above(fw,stage['trail_water'][-1]+.04)
                        if len(fw)<3: continue
                    fc = [world_to_cam(*p, cam_x, cam_y, cam_z, cos_c, sin_c, cos_p, sin_p) for p in fw]
                    avg_z = sum(p[2] for p in fc) / len(fc)
                    w_col = (77,135,157) if is_ghost else WHEEL_COLORS[w_mat]
                    render_polys.append((avg_z, fc, w_col, (140, 148, 158), (1,3) if w_mat=="tire_tread" and not water_clip else tuple(range(len(fc))), is_ghost))

        render_polys.sort(key=lambda item: item[0], reverse=True)
        for _, f_cam, col, edge_col, edges, is_ghost in render_polys:
            poly_2d = clip_poly(f_cam, fov, cx, cy)
            if len(poly_2d) >= 3:
                if is_ghost:
                    for i in edges:
                        seg=clip_line(f_cam[i],f_cam[(i+1)%len(f_cam)],fov,cx,cy)
                        if seg: pygame.draw.line(screen,(117,211,241),seg[0],seg[1],1)
                elif not wireframe_only:
                    pygame.draw.polygon(screen, col, poly_2d)
                    # Solid faces use shading rather than dense black outlines.
                else:
                    if wireframe_only==2:
                        pygame.draw.polygon(screen, edge_col, poly_2d, 1)
                    else:
                        draw_retro_face(screen,f_cam,poly_2d,edges,edge_col,fov,cx,cy)
        vehicles_end=time.perf_counter()
        # Bounded, replay-derived impact sprites. No rigid bodies or persistent debris.
        if high_detail and not wireframe_only:
            for event,age in impacts:
                for kind,x,y,z,opacity,radius in impact_samples(event,age):
                    pos=world_to_cam(x,y,z,cam_x,cam_y,cam_z,cos_c,sin_c,cos_p,sin_p)
                    if pos[2]<NEAR_Z: continue
                    px,py=cam_to_screen(*pos,fov,cx,cy)
                    if not -12<px<W+12 or not -12<py<H+12: continue
                    if kind=='spark':
                        pygame.draw.line(screen,(255,195,88),(int(px),int(py)),(int(px)+2,int(py)+1),1)
                    else:
                        size=min((3,5,7,9,12),key=lambda q:abs(q-fov*radius/pos[2]))
                        screen.blit(spray_sprites['smoke',size,max(1,min(3,int(opacity*3+.5)))],(int(px-size/2),int(py-size/2)))

        # 6. Weather Streaks
        if surface_key in ("rain", "snow"):
            p_col = (180, 215, 250) if surface_key == "rain" else (248, 252, 255)
            for p in weather_particles[:(110 if high_detail else 45)]:
                p[1] += (420.0 if surface_key == "rain" else 130.0) * p[2] * dt
                p[0] += (-65.0 if surface_key == "rain" else math.sin(p[1] * 0.03) * 35.0) * dt
                if p[1] > H:
                    p[1], p[0] = 0.0, rng.uniform(0, W)
                if p[0] < 0:
                    p[0] += W
                if surface_key == "rain":
                    pygame.draw.line(screen, p_col, (p[0], p[1]), (p[0] - 3, p[1] + 12), 1)
                else:
                    pygame.draw.circle(screen, p_col, (int(p[0]), int(p[1])), 1)

        if effective_cam==1:
            shift_pose=gear_motion(replay.frames,replay.cursor if replay.active else len(replay.frames)-1,gear,max_gears)
            cockpit.draw(screen,W,H,car_key,car,abs(speed)*3.6,rpm,gear,steer_angle,awd_lock,low_range,wiper_phase,surface_key,shift_pose)

        # --- CO-DRIVER PACENOTE BANNER ---
        pacenotes=stage.get("pacenotes", [])
        if in_loop is not None and not replay.active:
            prompt=("HOLD LEFT TO REPEAT / RELEASE TO EXIT" if loop_angle<BRANCH_ANGLE else
                    "RIGHT EXIT" if loop_exit_right else "REPEAT LOOP")
            pacenotes=[((car_x,car_y,car_z),prompt,(255,216,95))]
        elif not replay.active:
            for lp in stage.get('loops',[]):
                if approaching_loop(lp,car_x,car_z,car_yaw):
                    pacenotes=[((car_x,car_y,car_z),f"LOOP: LEFT LANE / {int(lp['min_kmh'])}+ KM/H",(255,216,95))]; break
        note=next(((pn_text,pn_col) for pn_pt,pn_text,pn_col in pacenotes
                   if math.hypot(pn_pt[0]-car_x,pn_pt[2]-car_z)<48.),None)

        if collision_debug:
            for outline in collider_outlines(stage):
                if (outline[0][0]-cam_x)**2+(outline[0][2]-cam_z)**2>120**2: continue
                points=[world_to_cam(*p,cam_x,cam_y,cam_z,cos_c,sin_c,cos_p,sin_p) for p in outline]
                for a,b in zip(points,points[1:]+points[:1]):
                    line=clip_line(a,b,fov,cx,cy)
                    if line: pygame.draw.line(screen,(255,85,210),*line,2)
        # --- DRIVING HUD ---
        cam_names = {1: "COCKPIT [F1]", 2: "CHASE [F2]", 3: "TV CAM [F3]", 4: "HELI [F4]"}
        awd_str = "4WD LOCK" if awd_lock else car["drive"] if car["drive"]!="4WD" else "4WD"
        low_str = " + LOW" if low_range else ""
        snd_str = "OFF" if audio.muted or not audio.enabled else "ON"

        cap_label=str(fps_caps[cap_idx]) if fps_caps[cap_idx] else 'UNLIMITED'
        extra=(f'TRAIL | 1-3 GEARS | BOOST OFF | CAP {cap_label}' if is_trail else f'STUNTS {stunt_score} | BOOST {boost*100:.0f}% | CAP {cap_label}')
        if not replay.active:
            if assist.target is not None: extra+=f' | HOLD {assist.target*3.6:.0f}'
            elif menu_state['assist']: extra+=' | ASSIST ON'
        unranked=(not finish_valid if goal_reached else mixed_tune or (boost_used and not field) or route_invalid)
        if unranked and not lan_mode: extra+=' | UNRANKED'
        if active_route.get('required_jump'): extra+=f" | JUMP {'OK' if jump_done else '--'}"
        if active_route.get('required_loop'): extra+=f" LOOP {'OK' if loop_done else '--'}"
        if not replay.active:
            if field:
                race_position=finish_position if finish_position is not None else field.position(live_pose[0],live_pose[2],active_lap,next_split_idx,active_route)
                race_text=f'P{race_position}/{len(field.cars)+1}  LAP {active_lap}/{lap_count}'
            elif race_mode=='GHOST': race_text='GHOST RACE' if ghosts else 'GHOST: SET A CLEAN BEST TIME FIRST'
            else: race_text=race_mode
        else: race_text='REPLAY'
        ui=hud_layout(W,H,effective_cam)
        if hud_mode!=2:
            white=(240,246,250); cyan=(172,231,249); yellow=(255,218,125)
            full=hud_mode==0
            cp=f'CP {next_split_idx-lap_missed}/{len(active_route["splits"])}' if not active_route.get('free') else 'FREE DRIVE'
            rows=[]; progress_bar=None
            def small(text,col=white): rows.append((font_sm,text,col))
            if replay.active:
                state_txt='PAUSE' if replay.rate==0 else f'{"PLAY" if replay.rate>0 else "REW"} {abs(replay.rate):.1f}x'
                small(f'VCR REPLAY | {state_txt}'+(f' | {tv_label}' if effective_cam==3 else ''),yellow)
                if full: small('SPACE: PAUSE | ARROWS: SPEED | F1-F4: CAM | P: EXIT',cyan)
                else: small('P: EXIT | SPACE: PAUSE',cyan)
                progress_bar=(replay.progress_ratio(),(255,85,70))
            elif effective_cam!=1:
                g_str='R' if gear==-1 else 'N' if gear==0 else str(gear)
                rows.append((font_lg,f'{abs(speed)*3.6:.0f} km/h  G{g_str}',white))
                progress_bar=(rpm/5800.,(255,80,70) if rpm>4930 else car['palette']['edge'])
            if full: small(f'{stage["title"]} | {car["short"]} | {cam_names[cam_mode]}')
            prefix='' if full else stage['title']+' | '
            if lan_mode and lan_viewer is None and lan.settings.get('mode')=='QUICK RACE':
                small(f'{prefix}{race_text} | RACE TIME {stage_timer:.1f}s',cyan)
                tick=lan.session.tick if lan.is_host else lan.tick
                if tick<180: small(f'RACE START IN {max(1,math.ceil((180-tick)/60))}',yellow)
                elif lan.results and all(r[3] is not None for r in lan.results): small('RACE COMPLETE',yellow)
                for rank,(slot,lap,gate,finished) in enumerate(lan.results,1):
                    if not full and slot!=view_slot: continue
                    label=f'AI {slot-lan.settings["players"]+1}' if slot>=lan.settings['players'] else f'P{slot+1}'
                    detail=f'FINISHED {finished/60:.2f}s' if finished is not None else f'L{lap}/{lan.settings["laps"]} CP {gate}/{len(stage["routes"][0]["gates"])}'
                    small(f'{rank}. {label} | {detail}',yellow if slot==view_slot else cyan)
            else:
                small(f'{prefix}{race_text} | {stage_timer:.1f}s | {cp}',cyan)
            if full:
                small(f'{surf["label"]} | {awd_str}{low_str} | {"RALLY" if render_tuned else "STOCK"} | SND {snd_str}')
                small(extra,yellow)
            elif not replay.active:
                if unranked and not lan_mode: small('UNRANKED',yellow)
                if not is_trail and (stage['id'] in ('stunts_arena','stunt_circuit') or assist.target is not None or boost<.999):
                    compact=[f'STUNTS {stunt_score}',f'BOOST {boost*100:.0f}%']
                    if assist.target is not None: compact.append(f'HOLD {assist.target*3.6:.0f}')
                    if active_route.get('required_jump'): compact.append(f"JUMP {'OK' if jump_done else '--'}")
                    if active_route.get('required_loop'): compact.append(f"LOOP {'OK' if loop_done else '--'}")
                    small(' | '.join(compact),yellow)
            if not replay.active and recovery.lost_time>.5: small('OFF ROAD / U: RECOVER',yellow)
            if lan_mode:
                small((lan_viewer.status() if lan_viewer is not None else lan.status())+' | ESC: LEAVE',cyan)
                if lan_viewer is not None:
                    small(('SPACE: PAUSE | ARROWS: SPEED | TAB: CAR' if full else 'SPACE: PAUSE | TAB: CAR')+(' | I: RETURN' if lan.is_host else ''),cyan)
                else:
                    if full and lan.is_host: small('F5: PAUSE | I: REPLAY | R: RESTART | P: SAVE',cyan)
                    count=lan.recovery_status.get(view_slot,0)
                    if full or count: small(f'U: RECOVER | {count} recovered'+(f' | +{5*count}s penalty' if lan.settings['mode']=='QUICK RACE' else ''),yellow)
                    elif lan.settings['mode']=='FREE DRIVE': small('U: RECOVER',cyan)
            elif stage['id']=='stunts_arena' and full: small(f'ROUTE [N]: {active_route["name"]}',cyan)
            if is_trail and not replay.active:
                _,si,ss,_,_,outside,_=sample_road_info(car_x,car_z,stage)
                _,target=trail_model.sector_pacing(si,ss,outside)
                small(f'SECTOR TARGET: {target*3.6:.0f} KM/H',cyan)
            if note: small(*note)
            if split_banner_timer>0 and not goal_reached and not replay.active: small(split_banner_text,split_banner_col)
            if surface_key=='water': small(f'FORD: {trail_model.water_depth(stage,car_x,car_z,car_y):.2f} m | SLOW',cyan)
            elif surface_key in ('mud','snow','rain','gravel') and full: small('LOW GRIP: '+surf['label'],yellow)
            if full and is_drifting and not replay.active: small('DRIFT / SLIP!',yellow)
            hud_panels.draw(screen,text_cache,rows,ui.left,ui.bottom,ui.panel_width,progress=progress_bar)

        if hud_mode==2 and lan_mode and lan_viewer is None and lan.settings.get('mode')=='QUICK RACE':
            tick=lan.session.tick if lan.is_host else lan.tick
            if tick<180:
                t=font_lg.render(str(max(1,math.ceil((180-tick)/60))),True,(255,218,80))
                screen.blit(t,(W//2-t.get_width()//2,H//3))
        if not replay.active and field and not goal_reached and (countdown>0 or race_elapsed<.75):
            label=str(math.ceil(countdown)) if countdown>0 else 'GO!'
            t=font_lg.render(label,True,(255,218,80)); screen.blit(t,(W//2-t.get_width()//2, H//3))
        if goal_reached and not replay.active and hud_mode!=2:
            best_t = records.get(rec_key, {}).get("best", last_finish_time or stage_timer)
            banner = pygame.Rect(W // 2 - 310, 180, 620, 174 if field else 92)
            pygame.draw.rect(screen, (14, 24, 20), banner, border_radius=8)
            pygame.draw.rect(screen, (80, 245, 135), banner, 2, border_radius=8)
            t1 = font_lg.render(f"[{earned_medal}] {last_finish_time:.2f}s  (" + ("UNRANKED" if not finish_valid else f"Best: {best_t:.2f}s") + ")", True, (255, 220, 80) if earned_medal == "GOLD" else (110, 255, 160))
            t2 = font.render("Local records | [P] TV Replay  [M] Next Stage  [R] Retry", True, (225, 245, 235))
            screen.blit(t1, (banner.centerx - t1.get_width() // 2, banner.y + 8))
            screen.blit(t2, (banner.centerx - t2.get_width() // 2, banner.y + 42))
            status=font_sm.render(f"{'TRAIL' if is_trail else 'RACE'} FINISHED | Missed gates: {missed_gates}" + (' | Unranked' if not finish_valid else ' | Valid result'),True,(230,230,205))
            screen.blit(status,(banner.x+18,banner.y+67))
            if field:
                for i,(name,tm) in enumerate(field.results(car['short'],last_finish_time)):
                    line=font_sm.render(f'{i+1}. {name}  '+(f'{tm:.2f}s' if tm is not None else 'RACING'),True,(220,230,235))
                    screen.blit(line,(banner.x+18,banner.y+87+i*18))

        if hud_mode!=2:
            # Radar Minimap
            mm_x, mm_y, mm_r = ui.map_x, ui.map_y, ui.map_radius
            sc=.09*mm_r/78; map_x,map_z=car_x,car_z
            static_map=active_route.get('strict',False)
            if static_map:
                map_x,map_z,sc=stage['_map_overview']; sc*=mm_r/78
            map_key=(stage['id'],mm_r)
            if static_map and map_key in map_cache:
                screen.blit(map_cache[map_key],(mm_x-mm_r,mm_y-mm_r))
            else:
                if static_map:
                    radar_surface=pygame.Surface((mm_r*2+1,mm_r*2+1),pygame.SRCALPHA)
                else:
                    if mm_r not in radar_cache:
                        radar_cache[mm_r]=pygame.Surface((mm_r*2+1,mm_r*2+1),pygame.SRCALPHA)
                    radar_surface=radar_cache[mm_r]
                    radar_surface.fill((0,0,0,0))
                mx0,my0=mm_r,mm_r
                pygame.draw.circle(radar_surface, (14, 18, 24, 165), (mx0, my0), mm_r)
                pygame.draw.circle(radar_surface, (95, 110, 130), (mx0, my0), mm_r, 2)
                for road in stage["roads"]:
                    pts = road["points"]
                    for i in range(len(pts) if road["loop"] else len(pts)-1):
                        rx1, rz1 = (pts[i][0] - map_x) * sc, (pts[i][2] - map_z) * sc
                        rx2, rz2 = (pts[(i + 1)%len(pts)][0] - map_x) * sc, (pts[(i + 1)%len(pts)][2] - map_z) * sc
                        if math.hypot(rx1, rz1) < mm_r and math.hypot(rx2, rz2) < mm_r:
                            surface=road['seg_surfaces'][i] if i<len(road['seg_surfaces']) else stage['default_surface']
                            colour={'mud':(195,117,67),'gravel':(210,179,116),'snow':(174,217,242),'rain':(132,170,210),'water':(85,180,207)}.get(surface,(225,235,245))
                            pygame.draw.line(radar_surface, colour, (mx0 + rx1, my0 - rz1), (mx0 + rx2, my0 - rz2), 2)
                if static_map:
                    map_cache[map_key]=radar_surface
                screen.blit(radar_surface,(mm_x-mm_r,mm_y-mm_r))
            target=active_route['splits'][next_split_idx] if next_split_idx<len(active_route['splits']) else active_route['goal']
            grx, grz = (target[0] - map_x) * sc, (target[2] - map_z) * sc
            gd = math.hypot(grx, grz)
            if gd > mm_r - 6:
                grx, grz = grx / gd * (mm_r - 6), grz / gd * (mm_r - 6)
            if not active_route.get("free"): pygame.draw.circle(screen, (255,204,80), (int(mm_x + grx), int(mm_y - grz)), 5)
            px,pz=(car_x-map_x)*sc,(car_z-map_z)*sc
            pd=math.hypot(px,pz)
            if pd>mm_r-4: px,pz=px/pd*(mm_r-4),pz/pd*(mm_r-4)
            for rk,rx,ry,rz,*rest in rivals_visible:
                qx,qz=(rx-map_x)*sc,(rz-map_z)*sc
                if math.hypot(qx,qz)<mm_r-3:
                    pygame.draw.circle(screen,(120,220,255) if rest[-1] else (255,115,85),(int(mm_x+qx),int(mm_y-qz)),3)
            player=(mm_x+px,mm_y-pz)
            pygame.draw.circle(screen, car["palette"]["edge"], player, 4)
            pygame.draw.line(screen, car["palette"]["edge"], player,
                             (player[0] + math.sin(car_yaw) * 11, player[1] - math.cos(car_yaw) * 11), 2)

            if not active_route.get('free') and not goal_reached and not replay.active:
                bearing=math.atan2(target[0]-car_x,target[2]-car_z)-car_yaw
                ax,ay=mm_x-mm_r+10,mm_y+mm_r+12
                p=(ax+math.sin(bearing)*8,ay-math.cos(bearing)*8)
                label=f'NEXT {math.hypot(target[0]-car_x,target[2]-car_z):.0f}m'
                tag=text_cache.render(font_sm,label,(255,225,150),2*mm_r-28)
                screen.blit(hud_panels.background(2*mm_r,21),(mm_x-mm_r,mm_y+mm_r+2))
                pygame.draw.line(screen,(255,207,80),(ax,ay),p,2)
                pygame.draw.circle(screen,(255,207,80),p,2)
                screen.blit(tag,(mm_x-mm_r+23,ay-tag.get_height()//2))
        if perf:
            avg,p95,low=monitor.summary; parts=monitor.parts
            p99,maximum,over25,over33=monitor.tail
            lines=[f'{clock.get_fps():.0f} FPS | {menu_state["detail"]} | {profile} | {cap_label} CAP | '+('SOLID','RETRO WIRE','DEBUG')[int(wireframe_only)],
                   f'FRAME avg {avg:.1f} ms | P95 {p95:.1f} | 1% low {low:.0f} FPS',
                   f'P99 {p99:.1f} | MAX {maximum:.1f} ms | >25ms {over25} | >33.3ms {over33}',
                   ' | '.join(f'{k} {v:.1f}' for k,v in parts.items()),
                   f'Terrain {len(terrain_draws)} | Road {len(road_draws)} | Props {len(prop_draws)} | Car faces {len(render_polys)}',
                   f'Work {sum(parts.values()):.1f} ms | Audio restarts {audio.underruns} | Terrain rejected {terrain_rejected}',
                   f'Wait {wait_ms:.1f} ms | H: {HUD_MODES[hud_mode]} | F11: {"REC" if capture.active else "CSV"}']
            if lan_mode and not lan_playback:lines.append(lan.net_status(now))
            hud_panels.draw(screen,text_cache,[(font_sm,line,(255,235,170)) for line in lines],10,40+10+sum(font_sm.get_height()+3 for _ in lines),min(W-20,740))
        if capture.active and not perf and hud_mode!=2:
            screen.blit(text_cache.render(font_sm,"REC CSV [F11]",(255,198,100)),(W-160,12))
        if lan_mode and not lan_playback and lan.phase!='LIVE':
            message='INSTANT REPLAY — I: RETURN' if lan.is_host and lan.replay is not None else 'SESSION PAUSED BY HOST — REPLAY' if lan.phase=='REPLAY' else 'SESSION PAUSED BY HOST'
            if lan.is_host and lan.replay is None: message+=' | F5: RESUME'
            banner=text_cache.render(font_sm,message,(255,224,150),W-24)
            pygame.draw.rect(screen,(18,25,31),(W//2-banner.get_width()//2-6,8,banner.get_width()+12,banner.get_height()+8),border_radius=4)
            screen.blit(banner,(W//2-banner.get_width()//2,12))
        shot_taken=screenshot_pending
        if screenshot_pending:
            save_screenshot(pygame,screen); screenshot_pending=False
        display_start=time.perf_counter()
        pygame.display.flip()
        done=time.perf_counter()
        monitor.finish({'Sim':max(0.,physics_ms-audio_ms),'Audio':audio_ms,'Cam':(camera_end-frame_start)*1000-physics_ms,
                        'Ground':(terrain_end-camera_end)*1000,'Road':(road_end-terrain_end)*1000,
                        'Scenery':(scenery_end-road_end)*1000,'Cars':(vehicles_end-scenery_end)*1000,
                        'FX/HUD':(display_start-vehicles_end)*1000,'Flip':(done-display_start)*1000})
        if capture.active:
            p=monitor.parts
            previous_trace=dict(frame=monitor.count,stage=stage['id'],detail=menu_state['detail'],sound=snd_str,camera=effective_cam,hud=HUD_MODES[hud_mode],opponents=len(rivals_visible) if lan_mode else len(field.cars) if field else 0,
                                work_ms=sum(p.values()),sim_ms=p['Sim'],audio_ms=p['Audio'],camera_ms=p['Cam'],ground_ms=p['Ground'],road_ms=p['Road'],scenery_ms=p['Scenery'],cars_ms=p['Cars'],hud_ms=p['FX/HUD'],flip_ms=p['Flip'],terrain=len(terrain_draws),road=len(road_draws),props=len(prop_draws),car_faces=len(render_polys),audio_restarts=audio.underruns,screenshot=int(shot_taken),
                                version="0.13.3",session=trace_session,route=active_route["name"],car=car_key,race_mode=race_mode,profile=profile,width=W,height=H,
                                render_mode=("SOLID","RETRO WIRE","DEBUG")[int(wireframe_only)],fps_cap=fps_caps[cap_idx],replay=int(replay.active or (lan_mode and lan_viewer is not None)),x_m=round(car_x,3),z_m=round(car_z,3),speed_kmh=round(abs(speed)*3.6,2))
            if lan_mode and not lan_playback:previous_trace.update(lan.net_metrics(now))
        else: previous_trace=None
        if not replay.active:
            car_x,car_y,car_z,car_yaw,pitch_vis,roll_vis,steer_angle,wheel_spin=live_pose
            rivals_visible=live_rivals

    if lan_mode and lan:
        lan.close()
        if lan.is_host:
            try:
                path=lan.save_replay()
                if path: print(f'LAN replay saved: {path}')
            except OSError as exc: print(f'LAN replay save failed: {exc}',file=sys.stderr)
    if capture.active or capture.rows: capture.stop()
    audio.stop_all()
    if lan_failure: lan_error_screen(screen,clock,font,font_lg,lan_failure)
    pygame.quit()
    sys.exit(0)


if __name__ == "__main__":
    main()
