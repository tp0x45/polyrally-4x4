# Physics — v0.13.3

> Applies to v0.13.3 unless a section specifies an earlier release. Versioned design notes and measurements are historical. For current controls and features, see the [Manual](MANUAL.md).


## Current simulation

The fixed 60 Hz driving step supports Arcade and Balanced profiles, longitudinal and lateral motion, keyboard assistance, surface grip, drivetrain controls and assisted stunt elements. Speedway banking adds signed crossfall forces. LAN uses the same full driving step for humans and CPU cars with approximate planar contacts; solo opponents remain path-constrained. Recovery is a separate policy, not a change to handling. The versioned sections below document the evolution of these systems.

## Historical design and implementation notes

### v0.13.0 status

No changes to the physical model, banking, vehicle configurations, contacts, AI or race/recovery rules. Continue to preserve the user-approved slip/drift feel. [Release review and RC acceptance checklist](RELEASE_REVIEW.md).

### v0.12.7 — host-only recovery policy, no dynamics changes

The reusable full-vehicle step, contact solver, banking, traction and drivetrain are unchanged. LAN recovery resets transient pose/velocity state at a validated anchor, preserves boost/stunt counters, excludes nearby traffic and rolls race progress back to that anchor; a five-second penalty applies to successful Quick Race recovery. CPU steering/lane targets are presentation-independent commands into the existing dynamics, not a separate physical model. See [World Integrity](WORLD_INTEGRITY.md).

### v0.12.6 — no drivetrain or handling changes

The new coastal GP uses existing road contact, bridge deck, corridor ground blending and approximate static tunnel wall circles. There is no new banking, drift or drivetrain model. Retained track surfaces, grades, ramps and loop geometry are identical; new scenery outside the main corridor can affect off-road collisions. No new water driving model. Speedway's existing 25-degree bank physics remains unchanged.

### v0.12.5 — signed banking (Speedway only)

Road crossfall is interpolated between vertices. With rightward lateral coordinate u and signed bank b, road height is centerline height + u tan(b), limited to road edges. Right-hand turns use negative b (outside/left edge higher). Approximate downhill horizontal acceleration along car-right is -g sin(b) cos(b) cos(vehicle yaw - road yaw), scaled by 0.45 in Arcade and 0.75 in Balanced, before existing lateral tire-grip damping. Forward grade includes the bank projection. Body roll follows the road orientation; the banked grounded-follow correction avoids small artificial launches, not deliberate jumps. This is a game-model approximation, not a suspension/tire-load solver or a guaranteed high-speed limit. Flat-road tire parameters, transmissions, stunts and legacy trail handling are unchanged; solo path-following rivals receive bank pose, not full bank dynamics. [Track elements](TRACK_ELEMENTS.md).

### v0.12.4 preservation

Vehicle dynamics, contact solver and all existing road surfaces remain unchanged. Banked turn physics is a future scoped change; preserve flat-road feel. See [track elements](TRACK_ELEMENTS.md).

### v0.12.3 — Shared human/CPU dynamics

CPU drivers use analog steering and throttle/brake commands from a pure-pursuit/curvature speed controller; the shared `VehicleSession` and existing mass-weighted contacts handle movement and collision. The physics formulas and single-player AI are unchanged. No teleportation or path-constrained rival movement in LAN Quick Race. CPU passing/recovery/loop navigation are preliminary. [Architecture](ARCHITECTURE.md) and [Testing](TESTING.md) describe the new validation.

### Historical v0.12.2 status

Physics equations and symmetric contact solver unchanged. Host pause freezes every full physical state without adding ticks; replay is read-only. Restart recreates all full states using the original configurations and spawn poses. See [LAN guide](MULTIPLAYER.md).

### v0.12.1 — LAN Free Drive prototype

One authoritative host and up to three clients. The host selects stage, physics profile, boost policy and exact human slot count. Each participant selects a car, tuning and assist independently; resolution/detail/camera are local. Launch through command-line Host/Join, then select a car in the graphical lobby with 1–7; the host presses Enter when all configured slots are occupied. Existing single-player mode is unchanged. LAN currently supports free drive on Stunt Park II, Speedway II and Rallycross; automatic transmission, keyboard input, no AI, no ranked race or recovery. See [LAN guide](MULTIPLAYER.md) and [testing](TESTING.md).

![Authoritative host and four human slots](docs/images/diagrams/lan_host_plan_0121.svg)

The core driving equations are unchanged from v0.12.0. In LAN, both local and remote commands enter the host's full physics instances. Mass-weighted planar contacts are resolved centrally; no client-side impulse. See the [test measurements](TESTING.md).

![Symmetric contact model](docs/images/diagrams/lan_contacts_0121.svg)

### Historical v0.12.0 status

The existing driving step is extracted into `vehicle_dynamics.py` and used by single player. A separate headless four-slot simulator and symmetric planar contact model prepare LAN. Stage geometry, normal single-player controls, legacy AI, records and audio remain unchanged. No playable multiplayer yet. See [Architecture](ARCHITECTURE.md) and [Multiplayer](MULTIPLAYER.md). Earlier release notes below are historical.


Units: meters, seconds, m/s, radians. The vehicle keeps a world horizontal velocity vector; each tick projects it into forward and lateral coordinates, applies longitudinal acceleration/resistance, damps lateral slip and rotates it back. The bicycle-style yaw rate uses wheelbase and steering angle, with a handbrake yaw assist. Airborne steering and lateral grip are reduced. This is a gameplay model, not an engineering vehicle simulation.

### Longitudinal calibration

Base acceleration is `(1.35 + 19 * power / mass)`, multiplied by 1.32 for tuned and 1.50 for Arcade. A bounded gear factor, grip cap and fifth-power speed taper set traction. A partial drag compensation term prevents the high gears from starving near the speed target. Rolling resistance and aerodynamic loss are applied separately. Grade is projected onto heading; its gravity component is scaled by 0.75 in Balanced and 0.45 in Arcade. Automatic shifting introduced in v0.9.8 uses engine RPM (5150 upshift, previous gear below 4250 downshift). Effective final drive maps the configured top speed to 5200 RPM in top gear before throttle offset; it affects shift selection and RPM display/audio, not the torque calculation. Reverse is capped at 11 m/s (39.6 km/h), and the brake input is interpreted as reverse throttle after the stopped hold. Stock top speed targets are unchanged; tuned targets are 1.25x stock. Actual speed varies with surface and incline. Low-range target speed is 0.55x normal.

Historical v0.9.4 dry-asphalt isolated numerical results (before RPM-based shifting), stock, 60 Hz, 120 s full throttle, no steering or obstacles:

| Vehicle | Balanced 0–100 km/h | Arcade 0–100 km/h | Balanced terminal km/h | Arcade terminal km/h |
|---|---:|---:|---:|---:|
| Duster | 8.5 s | 5.6 s | 157.3 | 157.5 |
| Panda | 10.0 s | 6.6 s | 134.5 | 134.6 |
| Niva | 9.7 s | 6.4 s | 136.5 | 136.6 |
| Defender | 10.2 s | 6.7 s | 129.5 | 129.7 |

These figures are computed from drivetrain helpers, not measured in a rendered game or compared to real vehicle specifications.

### Vertical motion

```mermaid
flowchart LR
  A[Road / ramp contact] -->|forward crossing of ramp lip| B[One launch impulse]
  B --> C[Airborne: integrate vertical speed]
  C -->|contact with floor| D[Land + sound]
  D --> A
```

Ramp launch vertical speed is forward Z velocity times ramp grade times 1.2 (Balanced) or 1.65 (Arcade). Game gravity is 14 or 11 m/s² respectively. No true suspension contact solver yet; pitch and roll are filtered visual approximations. The ramp uses a 12-segment deck with a quadratic lead-in, shared contact heights and lip grade. The loop detects a forward crossing in the marked left lane at minimum entry speed. Its path is a circular ribbon with smooth lateral displacement with a velocity term for gravity, throttle and braking, with an explicit arcade adhesion/speed floor of max(8 m/s, 40% of entry speed). At 270 degrees the driver selects the branch: holding Left returns to the left entry position for another revolution; otherwise the guided path ends in the right exit lane and normal driving resumes with a cooldown. The repeat branch merges left near the ground. The lateral path uses smoothstep interpolation; longitudinal speed and pitch remain assisted approximations. The loop remains guided, not a full rigid-body solver.

![Ramp profile and split-lane loop](docs/images/diagrams/stunt_geometry.svg)

*Deck and loop paths are sampled from the current geometry functions. Projection and airborne arc are illustrative; no rigid-body suspension or full loop adhesion model.*

### v0.9.6 additions and corrections

The above longitudinal foundation remains. Current speed is no longer clamped to a newly selected lower forward-speed target; resistance decelerates it naturally. E changes tune live; when a timed run has started it becomes unranked. Arcade boost (B) adds 4.8 m/s² while moving forward under throttle and grounded, up to 115% of the selected target speed, consumes 23% charge per second and regenerates 9% per second when inactive. Boosted solo runs are unranked; Arcade Quick Race permits boost since v0.10.0.

Off-road height is sampled from a cached 16 m triangulated terrain; road grade and direction come from the nearest eligible road segment. Terrain slope is estimated by local finite differences. Simple overlap contacts push the car away from selected props and damp velocity; they are not swept/rigid-body collisions. Scores: 100 points per airborne second plus 10 per horizontal metre for launched jumps; 1000 per loop revolution; 25 per quarter second of qualifying drift. Scoring is session-only and approximate.

### v0.9.7 service braking

Service brake acceleration magnitude is `10.5*grip + 2.0` in Arcade and `7.0*grip + 1.5` in Balanced (m/s²), replacing the previous `17*grip + 3.5`. Rolling and aerodynamic drag still apply; handbrake behavior is unchanged. In the isolated 60 Hz dry-asphalt full-braking test from 100 km/h, the Duster stops in 30.1 m (Arcade, 2.18 s) or 43.8 m (Balanced, 3.18 s). These are numerical model results, not actual road or in-game measurements.

### v0.10.0 keyboard assist and opponent physics

Core longitudinal, yaw, lateral grip, handbrake, jump and loop equations are unchanged. `DrivingAssist.step` operates only on pedal demand. Smart throttle is 1 − 0.62 × bounded cornering demand, derived from filtered steering, forward speed and grip, smoothed over time; full power returns on straight roads. Shift + Up captures the forward speed and uses bounded proportional/integral throttle control (no automatic braking or velocity clamp). On flat asphalt the isolated Duster test at 90 km/h stayed within 1 km/h over ten seconds. This does not guarantee speed on gradients or in lateral slip. Analog input, braking, handbrake, boost, reverse and airborne/loop conditions bypass the aid.

AI opponents share `longitudinal_step` and `automatic_controls`, but use road arc length and lookahead curvature for simplified lateral motion; v0.10.1 adds one-sided player contact without altering AI lateral dynamics. AI use stock engines and fixed individual pace factors. This is not a physically identical simulation or a balanced competitive AI model yet.

![Keyboard assistance and throttle control](docs/images/diagrams/driving_assist.svg)

*Concept illustration of current behavior. Smart throttle reduces accelerator demand, never clamps velocity. Speed Hold can undershoot uphill or overshoot downhill.*

### v0.10.1 contacts

Incorrect forward loop entrance uses a swept plane crossing and an arcade rebound; low-speed valid left approaches retain their prior rejection. Height-gated ellipsoidal rival contact projects the player outside the approximate envelope, removes inward relative velocity and applies damping. It is not an impulse-conserving two-body solver. Bridge rails use small overlapping contact circles, while the deck remains the same road-height contact surface. Core drive, steering, lateral grip, handbrake and assist equations are unchanged.

### 0.10.2 cosmetic feedback

Contact severity is derived from the magnitude of the change in horizontal velocity at the existing collision response, or vertical landing speed; below 2 m/s no FX event is recorded. Severity saturates at 15 m/s. The existing contact cooldown is retained; no new physical forces, damage, traction changes or collision rules. Shake is cosmetic and limited to 0.24 s; visual effects last at most 0.8 s. Race physics and record namespace remain unchanged.

### 0.10.3 cosmetic shifter

The approximately 150 ms lever animation is display-only. It neither delays actual shifts nor alters torque, RPM, drivetrain, grip, collision response or assist. Five/six-speed layouts are stylized. Replay gear values drive the animation; low range is a live visual state.

**0.10.4:** renderer-only maintenance; no changes to physics or handling.

### Historical terrain design proposal (v0.10.5)

The proposed technical trail needs a low-speed calibration pass before adding new forces. Existing low-range mode, slope, surface drag, grip and braking are the starting point. Current water is a visual/terrain treatment; a ford will need explicit water-region depth and resistance, feedback, and safe recovery rules. Do not claim buoyancy, axle articulation, wading capability or real vehicle limits from the existing model. See [Track Design](TRACK_DESIGN.md#future-track-design--not-implemented).

### 0.10.6 grade-driven gameplay

![Actual road elevation profiles](docs/images/diagrams/mountain_redesign.svg)

The existing longitudinal slope term and projection onto vehicle heading are exercised by the new road geometry. Durmitor reaches +27.9% / −16.8% grade and Morača +25.8% / −28.4% (sampled centerline, rise/horizontal run). These are local peak values, not entire-stage averages. No coefficient, gear, assist, grip or force equation has changed. Snow climbs may require lower gears and careful throttle; descending Speed Hold does not apply the brakes. The dedicated low-range technical trail and water resistance were still future scope in v0.10.6.


### 0.10.7 — Technical trail drivetrain and ford

![Actual trail geometry](docs/images/diagrams/trail_geometry.svg)

`trail.py` implements a stage-local gearbox: first gear nominal 12 km/h, second 24 km/h, reverse 8 km/h, 10.5 km/h automatic upshift with throttle and 6.5 km/h downshift. A soft power taper and bounded engine retard above target replace a hard clamp; the ford target is 3.3 m/s. On low-range-capable vehicles the trail-only drive multiplier is 1.5; the normal grip/drag lock factors are retained. Water depth is the positive difference between the horizontal water plane and sampled road bed inside the ford corridor (maximum 0.65 m). Grip is bounded by `0.60 - 0.20 * min(depth, 1)`; additional rolling drag is `0.09 * depth` plus `0.035 * depth` for 2WD. Existing longitudinal equations accept an optional drive multiplier defaulting to one, preserving the normal rally behavior. Gear/RPM mapping here is a gameplay calibration rather than a manufacturer ratio. Crossfall varies smoothly to 0.20 rad (11.5°); contact height incorporates signed lateral displacement times tan(bank), and the grade projected onto heading includes the bank contribution. Visual roll follows the bank. No full axle articulation, lateral gravity solver, buoyancy, engine flooding, rollover or mechanical damage.

### Presentation interpolation (0.10.8)

The fixed 60 Hz integration, collision response, timers and drivetrain are unchanged. Only the displayed pose is interpolated between consecutive simulation states (alpha = accumulator / STEP). Positions and steering are linear, wrapped orientation follows the shortest arc, and accumulated wheel rotation is linear. Large discontinuities snap rather than sweep across the scene. The resulting display latency is at most one fixed step. Replay uses fractional cursor samples without changing saved telemetry. See [presentation diagram](docs/images/diagrams/presentation_budget.svg).

### Performance II: rendering is not physics

![Cached geometry and presentation-only transformations](docs/images/diagrams/performance_geometry.svg)

The precomputed deck vertices use exactly the prior bank and ford-height formulas. Only rendering work changes; contact queries, fixed 60 Hz physics, driving aids, stunt logic, race validation, and trail drivetrain are unchanged. The earlier interpolation figure remains applicable.

### v0.11.1 — Racing Intelligence & Spatial Audio

Opponent lateral motion remains constrained to the road; contacts use the existing player ellipse and a longitudinal speed reaction on the rival. Difficulty scales target pace, not player physics. This is not a symmetric rigid-body impulse solver.

### v0.11.2 — Cinematic Replay & Racing Atmosphere

Broadcast and capture are presentation-only; no change to player or rival drivetrain, stage geometry, race rules or record keys from v0.11.1.

### v0.11.3 — No drivetrain or contact changes

The six new mountain warning signs are visual-only. Road geometry, banking, surface assignments, collision primitives, checkpoints and physics parameters are unchanged. Cached menu route lengths are horizontal road-centerline lengths; they do not change the race timer or ranking. [Turn placement and rendering](ARCHITECTURE.md).

### v0.11.4 — Rendering versus physical contact

![Road visibility schematic](docs/images/diagrams/road_visibility.svg)

Road top-face rejection and camera clearance are presentation-only; they do not modify road contact, bank, slope, launch speed, obstacle collision, drivetrain or records. All nine existing routes remain unchanged. A coarse heightfield and the separate road ribbon can still disagree visually, especially at crests; the painter renderer has no per-pixel terrain depth test.

Future trail balancing will investigate faster connecting stretches while retaining slow technical water, rock and steep-climb sectors. No changes to the two-gear trial model in this release.

### v0.11.5 — Contact and recovery boundaries

![Orientation-aware stunt foundation](docs/images/diagrams/oriented_stunts.svg)

The longitudinal drivetrain, lateral grip and normal steering formula remain unchanged. Buildings use an axis-aligned rectangle plus the existing player radius, with positional separation and existing damped normal response. Rock/cone and structural circle approximations are retained. Ramp gradient and exit velocity are now evaluated in the local yaw frame, and guided loop heading uses the element yaw. Current elements are zero-yaw. Recovery is an explicit discontinuity, not a force, and stops the car; it cannot create a ranked time. Visual shoulders do not change physical terrain. See [World Integrity](WORLD_INTEGRITY.md).

### v0.11.6 — Technical trail pacing and oriented stunts

The ramp launch, airborne, drift, tire and loop equations are unchanged. The second Speedway loop and three ramps use yaw π. The trail uses nominal soft gear targets of 12/24/40 km/h for forward gears, 8 for reverse. Automatic third is permitted only on open sectors, with 21.5 km/h upshift and 16 km/h downshift. Zone targets are 40 on open links, 18 on the ford approach, 12 in water, 24 in mud/climb/bank, 22 at rocks and 20 when off the road. Lower gear target still takes precedence; manual third cannot defeat the sector target. There is no hard clamp; driver braking matters. Existing low-range torque, water depth and traction remain unchanged. These are arcade gameplay calibrations, not real vehicle specifications.

### v0.11.7 — Surface and ramp placement

No drivetrain, grip coefficients, steering, braking or flight integrator changes. New native asphalt/gravel/mud sectors exercise the existing model. The three low rally ramps use the exact existing deck/launch rule, including Skadar's rotated second ramp. Test sampling confirms level approach/deck alignment and 35 m of centerline landing space, not safe landings at all speeds or steering inputs. Human testing is still needed.


### v0.11.8 — Mountain contact and grade changes

Normal longitudinal, steering, slip and gearbox code is unchanged. `road_info` continues to use the authored road elevation for on-road contact. For the three mountain stages `height_at` blends to the road bed 0.12 m below the centerline-derived local road height and returns to the coarse field across 3 m outside the road. Bridge/river ground is excluded; the physical shoulder blend is approximate at miters while visual ribbons join the exact coarse boundary. The Durmitor 0.85 m constructed crest uses the existing ramp/launch/contact code (not a new natural-terrain jump solver). Lovcen now has a short descent; Moraca grip variation uses existing rain/gravel parameters.

![Actual clipped Lovcen road corridor](docs/images/diagrams/mountain_corridor_0118.svg)

![Mountain route and elevation comparison](docs/images/diagrams/mountain_refinement_0118.svg)

### v0.11.9 — Frozen driving model

No changes to throttle response, sliding, braking, drivetrain, contact/terrain equations or stunt trajectories. Cached geometry and the depth queue are presentation-only; F11 captures position and speed for diagnostics and does not feed the simulation. The prior mountain physical corridor and recovery behavior are retained.
