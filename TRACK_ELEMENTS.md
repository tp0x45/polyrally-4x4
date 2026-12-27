# Track elements and driving experience

> Applies to v0.13.3 unless a section specifies an earlier release. Versioned design notes and measurements are historical. For current controls and features, see the [Manual](MANUAL.md).


## v0.13.0 status

No new track elements. Speedway banking, ramps and loops, the one-road Park and Coastal GP remain the current accepted geometry baseline. [Release review and RC acceptance checklist](RELEASE_REVIEW.md).

## v0.12.7 status

Existing banking, stunts and world design are retained. Shared LAN stunt challenges and loop-course CPU racing remain future work; Coastal GP is now a LAN Quick Race venue. No geometry changes.

## v0.12.6 — implemented world experience

![Actual coastal circuit, landmark groups and elevation](docs/images/diagrams/world_experience_0126.svg)

The coastal concept is now an implemented one-road circuit, not a geographical reconstruction. The earlier proposed sketch remains below. The former city/pass route is no longer selectable. New bridge/tunnel and mixed-grip village give distinct sectors, with clear start and guideposts. Six retained rally/trail stages receive limited landmark additions; no new crossings, surface changes, extra ramps or changes to established grades. A broader rhythm/geometry pass remains possible after local acceptance.

## v0.12.5 — implemented banking and Park III

![Actual route geometry, banking profile and cross-section](docs/images/diagrams/banking_park_0125.svg)

The initial Speedway III concept below was refined in implementation: retain the established alignment and stunt approaches, add two smoothly tapered banks (25° peak), red/white edges and two landmarks. This is not a wholesale Speedway layout replacement. Park III is now a single 2.114 km circuit with three ramps, two loops, gravel sweepers, optional off-road mud zones, Free Drive and a Stunt Lap; the six-road Park II network and separate alleys/pad routes are removed. No crossing roads. The bank model and signed-force test are described in [Physics](PHYSICS.md). Existing solo AI is still constrained path-following; LAN Quick Race at Speedway awaits full-model AI validation. The sketches below remain historical design concepts, not screenshots.

## Historical design concepts (v0.12.4)

The following sketches explore banking, circuit readability and scenery. They are concept art, not gameplay screenshots or specifications of the final implementation.

![Banking cross-section](docs/images/concepts/banked_turn_0124.svg)

Use smooth signed crossfall, continuous physical road height and visual deck, matching shoulder geometry and surface forces; validate sign in both turn directions, transitions, drift and AI. 8–15° rally, 20–30° speedway, 35–45° only after validation. Flat road behavior must remain unchanged. The frictionless design speed is sqrt(g R tan(theta)), not a game speed limit.

![Speedway III concept](docs/images/concepts/speedway_iii_0124.svg)

Two large banks, high-speed straight, two loops, jumps, gravel chicane, grandstands, tower, start gantry and clear landmarks. Preserve safe approaches, landings, ordered gates and revision-specific records. Validate CPU driving before enabling LAN races on the track.

### Coastal circuit concept

![Coastal GP concept](docs/images/concepts/adriatic_coastal_gp_0124.svg)

The proposed fictional coastal circuit combines a waterfront, tunnel, bridge, village and promenade without transverse roads. The implemented version uses its own stage identifier and record namespace. Improve Rallycross rhythm/banking, Stunt Park skill zones and elevation, Durmitor village/forest/crests, Lovcen retaining walls and viewpoint, Skadar shoreline and village, Moraca tunnel/bridge contrast, Extreme Trail quicker connectors. Low-poly style and safe scenery clearance; not more objects merely for density.

See the [Roadmap](ROADMAP.md) for remaining multiplayer and track work.
