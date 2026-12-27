# Visual asset index

This directory contains technical diagrams, design concepts, offline previews and gameplay captures. SVGs are standalone and editable. Historical figures are labeled by release; concepts and offline previews are not screenshots.

## Implemented-system diagrams

| Figure | Asset | Basis |
|---|---|---|
| 01 | [Runtime architecture](diagrams/runtime.svg) | Current module and data flow; schematic |
| 02 | [CPU rendering pipeline](diagrams/render_pipeline.svg) | Current rendering approach and three V modes; schematic |
| 03 | [Driving assistance](diagrams/driving_assist.svg) | Current keyboard input/assist rules; schematic |
| 04 | [Shared stunt geometry](diagrams/stunt_geometry.svg) | Ramp and loop sampled from actual `stunts.py`; projected and annotated |
| 05 | [Race finish](diagrams/race_finish.svg) | Current finish/validation logic; schematic |
| 06 | [Road clearance and bridge](diagrams/road_clearance_bridge.svg) | Current clearance/bridge approach; schematic |
| 09 | [Impact feedback](diagrams/impact_feedback.svg) | Current bounded replay-aware FX; schematic |

| 11 | [Mountain redesign](diagrams/mountain_redesign.svg) | Actual v0.10.5 / v0.10.6 road coordinates and elevation comparison |
| 12 | [Trail geometry](diagrams/trail_geometry.svg) | Actual v0.10.7 route and elevation from `tools/preview_trail.py` |
| 13 | [Presentation and CPU budget](diagrams/presentation_budget.svg) | Implemented v0.10.8 interpolation, visibility and LOD; schematic |

| 14 | [Geometry reuse and painter ordering](diagrams/performance_geometry.svg) | Implemented v0.10.9 caching and sorting; schematic |
| 15 | [Audio stream and frame monitor](diagrams/performance_audio.svg) | Implemented v0.10.9 audio service and profiling; illustrative timing |

## Design concepts

| Figure | Asset | Basis |
|---|---|---|
| 07 | [Mountain rally baseline](concepts/mountain_rally_baseline.svg) | Archived v0.10.5 road elevation profiles; original design annotations |
| 08 | [4×4 Extreme Trail](concepts/extreme_trail.svg) | Historical proposed route; v0.10.7 implementation differs |
| 10 | [Vehicle silhouettes](concepts/vehicle_silhouettes.svg) | Reconstructed art direction sketch, not actual meshes or factory drawings |

## Existing offline previews

Additional previews are stored directly under `docs/`.

| Preview | Provenance |
|---|---|
| [Vehicle meshes](../vehicle_preview.png) | Actual game meshes projected offline using `tools/preview_meshes.py` |
| [Speedway map](../circuit_map.png) | Current route data using `tools/preview_track.py` |
| [Scenic map and loop](../scenic_preview.png) | Historical v0.9.9 geometry using `tools/preview_scenic.py` |
| [Cockpit](../cockpit_preview.png) | Overlay draw calls on a mock background using `tools/preview_cockpits.py` |
| [Gear positions](../shifter_preview.png) | Offline cockpit tool, not a screenshot |

Optional Pillow is used by the existing preview scripts; it is not a gameplay dependency. SVG illustrations do not require a generator to view or edit. Optional matplotlib regenerates the mountain comparison via `tools/preview_mountains.py` and the archived coordinate data.

## Real screenshots

[Gameplay screenshots](screenshots/README.md) includes v0.13.3 in-engine captures and five historical player-supplied v0.11.3 captures. Do not label diagrams, mock backgrounds or offline projections as screenshots. README, Manual and Testing now link the captured files. Original project diagrams and previews are covered by the project's existing MIT license; no third-party reference photographs are included.

## v0.11.1 addition

[Rival decision and spatial sound pipeline (schematic).](diagrams/racing_spatial_audio.svg) — original diagram of the implemented system.

## v0.11.2 addition

[Single-view broadcast director and capture pipeline (schematic).](diagrams/broadcast_cameras.svg) — original diagram of the implemented system.

## v0.11.3 additions — complete visual archive

| Asset | Basis |
|---|---|
| [Broadcast storyboard SVG](concepts/broadcast_storyboard.svg) · [PNG](previews/broadcast_storyboard.png) | Camera design storyboard |
| [Spatial audio concept SVG](concepts/spatial_audio_concept.svg) · [PNG](previews/spatial_audio_concept.png) | Original reconstruction of listener-relative racing sound concept |
| [Broadcast engineering PNG](previews/broadcast_cameras.png) | v0.11.2 engineering diagram; [SVG source](diagrams/broadcast_cameras.svg) |
| [Racing spatial audio engineering PNG](previews/racing_spatial_audio.png) | v0.11.2 engineering diagram; [SVG source](diagrams/racing_spatial_audio.svg) |
| [Menu landscapes](previews/menu_landscapes.png) | Offline output of actual `menu_art.py` and route geometry via `tools/preview_menu.py`; not a screenshot |

The gallery contains no external reference photographs.

## v0.11.4 additions

[HUD and frame stability](diagrams/hud_stability.svg) · [Mountain road visibility and terrain rejection](diagrams/road_visibility.svg) · [Player screenshot archive](screenshots/README.md). Both new SVGs are engineering schematics, not screenshots.

## v0.11.5 — World integrity and future concepts

| SVG source | PNG preview | Classification |
|---|---|---|
| [world_integrity](diagrams/world_integrity.svg) | [PNG](previews/world_integrity.png) | Implemented targeted remedies; schematic |
| [vehicle_recovery](diagrams/vehicle_recovery.svg) | [PNG](previews/vehicle_recovery.png) | Implemented recovery; schematic |
| [oriented_stunts](diagrams/oriented_stunts.svg) | [PNG](previews/oriented_stunts.png) | Implemented orientation foundation; schematic |
| [stunt_track_expansion](concepts/stunt_track_expansion.svg) | [PNG](previews/stunt_track_expansion.png) | Future Speedway / Stunt Park design |
| [rally_redesign_storyboard](concepts/rally_redesign_storyboard.svg) | [PNG](previews/rally_redesign_storyboard.png) | Future rally design and pacing |
| [lan_multiplayer](concepts/lan_multiplayer.svg) | [PNG](previews/lan_multiplayer.png) | Future LAN / split-screen / contact design |

All are original reconstructed English diagrams, not gameplay screenshots. Regenerate with `python tools/preview_world_integrity.py` (optional CairoSVG for PNG; not a runtime dependency). See [World integrity](../../WORLD_INTEGRITY.md), [Level design](../../LEVEL_DESIGN.md), [Multiplayer](../../MULTIPLAYER.md).

[Track pacing](concepts/track_pacing.svg) · [PNG](previews/track_pacing.png) — future Extreme Trail speed profile, illustrative rather than measured.

## v0.11.6 — Actual route geometry and pacing

[Expansion layouts SVG](diagrams/expansion_layouts.svg) · [PNG preview](previews/expansion_layouts.png) — generated from game coordinates and programmed targets with `python tools/preview_expansion.py` (optional matplotlib). Historical concepts and screenshots remain intact.

## v0.11.7 — Rally route comparison

[Rally redesign SVG](diagrams/rally_redesign_0117.svg) · [PNG](previews/rally_redesign_0117.png). Historical Rallycross and Skadar samples from archived JSON, with new surface colors, water, gates and jumps. Regenerate with `python tools/preview_rally_redesign.py` (optional matplotlib). Previous concept plates and screenshots remain untouched.

## v0.11.8 — Mountain refinement and corridor clipping

- [Mountain route comparison (SVG)](diagrams/mountain_refinement_0118.svg) · [PNG](previews/mountain_refinement_0118.png): actual route and elevation data.
- [Clipped Lovcen corridor (SVG)](diagrams/mountain_corridor_0118.svg) · [PNG](previews/mountain_corridor_0118.png): actual cached world mesh at a switchback, top-down schematic; not a gameplay screenshot.
- Reproduce both with `python tools/preview_mountain_0118.py` (optional matplotlib; not a runtime dependency).

## v0.11.9 performance polish

[Performance polish diagram and paired measurements](diagrams/performance_polish_0119.svg) · [PNG preview](previews/performance_polish_0119.png). Schematic presentation pipeline and measured static CPU timing, not a gameplay screenshot. Reproduce with `python3 tools/preview_polish.py` (optional matplotlib) after running the paired benchmark.

## v0.12.0

- [Multi-vehicle architecture](diagrams/multi_vehicle_0120.svg) / [PNG preview](previews/multi_vehicle_0120.png): implemented headless four-slot simulation and planned LAN transport. Not a gameplay screenshot.

## v0.12.1 — LAN and external timing

- [Contact model SVG](diagrams/lan_contacts_0121.svg) · [PNG](previews/lan_contacts_0121.png): conceptual schematic of implemented mass-aware contacts.
- [Timing SVG](diagrams/lan_timing_0121.svg) · [PNG](previews/lan_timing_0121.png): actual v0.12.0 headless development and user measurements.
- [Host plan SVG](diagrams/lan_host_plan_0121.svg) · [PNG](previews/lan_host_plan_0121.png): current prototype plus next steps.
- [Lobby SVG](diagrams/lan_lobby_0121.svg) · [PNG](previews/lan_lobby_0121.png): reconstructed concept, not a screenshot.

Reproduce via `python tools/preview_lan.py` (optional CairoSVG for PNG output).

## v0.12.4 — experience refinement

- [Seven cockpit overlays](previews/cockpit_0124.png), [shifter](previews/cockpit_shifter_0124.png) — offline draw calls on mock background, not screenshots.
- [Road visibility](diagrams/road_visibility_0124.svg) — implemented policy schematic.
- [Banked turn](concepts/banked_turn_0124.svg), [Speedway III](concepts/speedway_iii_0124.svg), [Adriatic Coastal GP](concepts/adriatic_coastal_gp_0124.svg) — historical design sketches; see v0.12.5/v0.12.6 implemented geometry.

## HUD layout

[Placement schematic](diagrams/hud_layout_0133.svg) · [PNG](previews/hud_layout_0133.png) — actual layout anchors with illustrative panel contents; not gameplay capture.
