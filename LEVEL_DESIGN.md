# Level Design — v0.13.3

> Applies to v0.13.3 unless a section specifies an earlier release. Versioned design notes and measurements are historical. For current controls and features, see the [Manual](MANUAL.md).


## Current design direction

Keep circuits readable, preserve handling and vary pacing through surface, curvature, elevation, stunts and scenery rather than intersecting roads. The nine current stages include two stunt circuits, five other rally/racing locations, the coastal circuit and the technical trail. See [Track design](TRACK_DESIGN.md) and [Roadmap](ROADMAP.md) for current details.

## Historical design and implementation notes

### v0.13.0 status

All nine locations unchanged; repeated world/solo AI audit identical to v0.12.6. No new road intersections. Actual navigation, banking and stunt feel remain local acceptance items. [Release review and RC acceptance checklist](RELEASE_REVIEW.md).

### v0.12.7 status

No new roads or scenic changes. Coastal GP now supports LAN Quick Race with mixed human/CPU grids. The earlier readable single-road layout remains the design baseline; local visual acceptance is still pending.

### v0.12.6 — readable coastal circuit and scenic identity

![Actual coastal circuit, landmark groups and elevation](docs/images/diagrams/world_experience_0126.svg)

Coastal GP replaces the point-to-point Podgorica route: fast waterfront, gradual rise, canal bridge, inland tunnel, descent and gravel village corners. No transverse roads. The remaining six non-stunt venues receive small authored groups, not a wholesale rhythm/geometry redesign: Rallycross service buildings, Durmitor alpine landmarks, Lovcen stone-village/viewpoint approach, Skadar lakeside village, Moraca canyon rocks, Extreme Trail base and ridge landmarks. Existing ramps, grades and driveable obstacle layouts stay intact; off-road solid props can change exploration. Further structural redesign of these stages is deferred until playtesting. Speedway III/Park III are unchanged.

### v0.12.5 — two distinct stunt circuits

Speedway III adds two fast banked sections, an additional grandstand and a tower while preserving the proven alignment and stunt approaches. Park III replaces the confusing internal road network with a single continuous practice circuit: three jumps, two loops, two gravel sectors and optional off-road mud practice. No transverse or intersecting roads. Coast replacement and other scenic improvements remain the next phase. [Actual geometry](docs/images/diagrams/banking_park_0125.svg).

### v0.12.4 — historical track experience plan

No stage geometry changes. See [proposed banking, Speedway and coast concepts](TRACK_ELEMENTS.md).

### v0.12.3 status

Rallycross is the first supported LAN Quick Race course, with all nine ordered gates and 1/3/5 laps. Speedway and Stunt Park remain Free Drive venues. No layout, scenery or collision geometry changes. Speedway loop-driving AI requires dedicated validation before enabling race mode there.

### Historical v0.12.2 status

No stage changes. Host-wide reset can restart the Stunt Park, Speedway or Rallycross Free Drive grid without reconnecting; individual recovery remains deferred. See [LAN guide](MULTIPLAYER.md).

### v0.12.1 status

Stunt Park II, Speedway II and Rallycross are selectable for LAN Free Drive; no track geometry changes. Stunt Park is the initial multiplayer pushing/test arena, with competitive modes deferred. [LAN guide](MULTIPLAYER.md).

### Historical v0.12.0 status

The existing driving step is extracted into `vehicle_dynamics.py` and used by single player. A separate headless four-slot simulator and symmetric planar contact model prepare LAN. Stage geometry, normal single-player controls, legacy AI, records and audio remain unchanged. No playable multiplayer yet. See [Architecture](ARCHITECTURE.md) and [Multiplayer](MULTIPLAYER.md). Earlier release notes below are historical.


Design principle: retain engaging acceleration, steering, grip, handbrake and sliding; use terrain and track sectors to introduce new challenges. Fictionalized Montenegrin locations should have a clear identity rather than uniformly spaced curves and generic objects. The route audit is a baseline, not a substitute for playtesting.

![Historical Speedway and Stunt Park concepts](docs/images/concepts/stunt_track_expansion.svg)

### v0.11.6 — Stunt & Trail Expansion (implemented; local acceptance pending)

- **Speedway II:** two big jumps, two small rhythm ramps, two loops, chicane, relocated native mud and gravel. The new east-side stunts are rotated 180 degrees. Existing tunnel/bridge and first ramp/loop retained. The route uses 22 directional checkpoints and at least one successful jump and loop per ranked lap.
- **Stunt Park II:** clear functional lanes, 54 m wide drift pad, eastern obstacle area, only north/south cross connectors. Five selectable routes; no multiplayer yet.
- **Extreme Trail II:** third gear and 40 km/h soft targets on open links. Keep 12 km/h ford, 24 km/h mud/climb/bank, 22 km/h rock sector and the existing physical obstacles. Manual gear 3 is available but the sector target still applies. No forced shortcuts.

![Speedway II, Stunt Park II and Extreme Trail II — actual authored routes and programmed pace](docs/images/diagrams/expansion_layouts.svg)

### v0.11.7–0.11.8 — Original Montenegro Rally Redesign concepts (historical plan)

![Rally location storyboard](docs/images/concepts/rally_redesign_storyboard.svg)

| Location | Identity and interventions |
|---|---|
| Durmitor | Snowy forest, serpentine, village, exposed crest, short natural jump and faster descent. Resolve scenery and terrain anomalies first. |
| Lovćen | Asphalt hill climb: tighter combinations, a flatter acceleration sector, stone walls, viewpoint and final climb. Downhill variant only after validation. |
| Skadar | Gravel drift, small natural jumps, muddy shore, causeway/bridge and lakeside village. |
| Coast | Rebuild the very gentle highway geometry: city, fast road, mountain pass, descent and seaside sprint. |
| Morača | Keep two tunnels and bridge; remove repetitive transitions, vary rocky passes, guardrail design and viewpoints. |
| Proving Ground | Short rallycross circuit with mixed grip, drift, low ramps and technical corners; distinguish it from the slow trail. |

Every 10–20 seconds of a target lap should offer a meaningful change in pace or landscape, not necessarily an obstacle. Preserve enough time for acceleration and braking. Use intentional scenery placement, not random clutter. Prefer landmarks and surface/grade transitions over more polygons. New natural jumps must have a predictable landing zone. Synthetic stunt orientation tests are a foundation, not proof of a safe layout.

### Release gates

Archive old and new coordinates; run the static [track audit](tools/track_audit.py), check approach, landing, gate order, safe anchors, structural clearances and AI finish in both profiles. Compare F10/F11 at the same track positions. Every materially changed route or trial rule gets a new record revision; previous records remain stored. Keep local player screenshots and design concepts in the asset archive. Do not promote a concept drawing to a gameplay screenshot.

[World integrity](WORLD_INTEGRITY.md) · [Track design](TRACK_DESIGN.md) · [LAN plan](MULTIPLAYER.md).

![Extreme Trail proposed speed rhythm](docs/images/concepts/track_pacing.svg)

The graph is a design target, not measured vehicle speed or an implemented limiter.

### v0.11.7 — Implemented first rally pass

![Historical Rallycross and Skadar routes and elevations (retired coastal panel omitted)](docs/images/diagrams/rally_redesign_0117.svg)

Rallycross prioritizes rhythm, mixed grip and a tight mud bend rather than hill climbing. Skadar retains a relatively flat route but introduces two small gravel-colored ramp decks (not natural terrain crests), shoreline scenery and alternating surfaces. The new coastal route replaces the almost straight highway with an inland pass and descent. A water crossing and new bridge were deliberately deferred; the lake route is dry. The historic alternate polygon hill climb is replaced by a sprint. Durmitor, Lovćen and Morača remain the next design pass.


### v0.11.8 — Implemented mountain pass

Durmitor: clear start, small authored crest ramp, forest/snow sections, village and open summit. Lovcen: technical asphalt with a short downhill break in the middle, 9.6 m width, clearer signs and rocky upper sectors. Moraca: retain the long route and bridge/tunnel structure; add wet climb and gravel ridge contrast. No new artificial loops on the mountain roads. The existing route geometry is selectively modified, not wholly rebuilt.

![Mountain route and elevation comparison](docs/images/diagrams/mountain_refinement_0118.svg)

### v0.11.9 — Track design freeze

All nine stage definitions, surface sectors, obstacles and checkpoint sequences are unchanged from v0.11.8. Use real matched F11 drives and screenshots to identify remaining problem sectors; do not add new geometry until the acceptance pass.
