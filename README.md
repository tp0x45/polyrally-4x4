# Poly Rally 4x4

**A retro 3D rally, racing and stunt driving game — built in Python and Pygame.**

![Adriatic Coastal GP — Duster, chase camera, MINIMAL HUD](docs/images/screenshots/adriatic-coast-0133.png)

*In-engine capture from v0.13.3.*

## About this project

Poly Rally 4x4 began as a personal experiment in software development with generative AI (GenAI), drawing inspiration from the retro driving games I enjoyed growing up, particularly *Stunts* (1990, also known as *4D Sports Driving*). The idea was to explore how far an iterative human–AI development process could take a small, CPU-rendered driving simulation. The experiment grew into a surprisingly playable game and a useful foundation for further development. Human direction, playtesting, design choices and iterative review shaped the result alongside AI-assisted coding, documentation and illustration.

The development process involved hands-on experimentation with OpenAI's ChatGPT and Google's Gemini in coding, design, testing and documentation.

The project is shared as both a game and an educational exploration of software rendering, vehicle dynamics, procedural worlds, audio synthesis and networked simulation. It is an independent project, not a remake using the original game's assets, and is not affiliated with the original game or vehicle manufacturers.

## Features

- Seven stylized vehicles: Duster, Panda, Niva, Defender, Yugo, Golf II and Samurai.
- Nine fictional stages inspired by Montenegro, including Speedway, Stunt Park, mountain roads and Adriatic Coastal GP.
- Arcade and Balanced driving, drifting, changing grip, 4×4 traction, ramps, loops and banked corners.
- Solo Quick Race, Time Trial, Ghost, Free Drive and a technical 4×4 trial; modes vary by stage.
- Four cameras, individual animated cockpits, broadcast replay, synthesized engine and surface sounds.
- Trusted IPv4 LAN multiplayer: up to four cars, mixed human/AI races on Rallycross and Coastal GP, host-owned pause, restart, recovery and replay.
- A software 3D renderer with Solid, Retro Wire and Debug Mesh modes; no separate GPU programming library or downloaded runtime art assets.

**Release status: v0.13.3 — source pre-release, not v1.0 stable.** Linux Mint is the primary development/playtest platform. macOS, Windows and Raspberry Pi instructions are provided, but native execution and performance have not yet been verified on those platforms. See [known limitations and acceptance criteria](RELEASE_REVIEW.md).

## Quick start

Download the source from the [Releases page](https://github.com/tp0x45/polyrally-4x4/releases) or clone the repository:

```bash
git clone https://github.com/tp0x45/polyrally-4x4.git
cd polyrally-4x4
```

### Windows x64 (portable executable)

If a Windows ZIP package is available on the [Releases page](https://github.com/tp0x45/polyrally-4x4/releases), extract the entire archive and run `polyrally-4x4.exe`. No Python installation is needed. Windows builds are experimental and unsigned; check the release notes for testing status. If no Windows package is available, follow the source instructions below.

### From source

Install Python **3.12 recommended** (code requires 3.10 or later; use a version for which Pygame is available). Download/extract the source ZIP or clone this repository using its GitHub Code → HTTPS URL. Open a terminal in the directory containing `polyrally.py` (GitHub ZIP directory names may include the version). No compiler, PyInstaller or GitHub account is needed to play from source if a Pygame wheel or OS package is available.

### Linux (Ubuntu / Mint / Debian)

```bash
sudo apt update
sudo apt install python3 python3-venv python3-pip
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python polyrally.py
```

### macOS (Intel or Apple silicon)

Install a native Python 3.12 distribution from [python.org](https://www.python.org/downloads/) or an equivalent package manager. In Terminal, use the matching native Python interpreter:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python polyrally.py
```

### Windows (PowerShell)

Install [Python 3.12](https://www.python.org/downloads/) with the Python launcher. In PowerShell, use the environment's interpreter directly; no activation or execution-policy change is required.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe polyrally.py
```

### Raspberry Pi (experimental)

Use a graphical Raspberry Pi OS installation, preferably 64-bit on Pi 4 or Pi 5. A distro-provided Pygame avoids building SDL from source. Check that it meets the project's minimum version (2.5).

```bash
sudo apt update
sudo apt install python3 python3-venv python3-pygame
python3 -m venv --system-site-packages .venv
source .venv/bin/activate
python -c 'import pygame; print(pygame.version.ver)'
python polyrally.py
```

If the distro's Pygame is missing or too old, use `python -m pip install -r requirements.txt` inside the environment with a compatible wheel, or use a newer OS. Begin at 800×600, LOW detail and a 30 FPS cap (F9). Actual Pi performance is not yet measured. See the [manual](MANUAL.md) for troubleshooting and platform details.

## Play

Choose a car and stage in the garage. Up/Down selects a setting; Left/Right changes it; Enter starts. The default is Arcade with automatic transmission and driving assistance.

| Key | Action |
|---|---|
| Arrows / Space | Drive, brake, steer / handbrake |
| F1–F4 | Cockpit, chase, TV, helicopter |
| M / N | Next stage / route (solo) |
| E / T / A / Z | Tune, transmission, manual shifts (solo) |
| B + Up or Ctrl + Up | Arcade boost when allowed |
| U / R | Recover / restart |
| P / I | Replay / recent replay (solo) |
| F8 / F9 | Detail / frame cap |
| F10 / F11 / F12 | Performance display / CSV / screenshot |
| H / V / S | HUD density (MINIMAL default) / visual mode / sound |

The compact translucent HUD keeps the upper view clear. H cycles MINIMAL → CLEAN → FULL; F10 opens performance and network diagnostics.

[Full controls and stage guide](MANUAL.md).

![Cockpit themes — offline draw-call preview](docs/images/previews/cockpit_0124.png)

*Original procedural cockpit overlays rendered offline for documentation, not an in-game screenshot.*

## Screenshots

| Lovcen Hill Climb — Golf II, chase camera, MINIMAL HUD | Lovcen Hill Climb — Yugo cockpit, MINIMAL HUD |
|---|---|
| ![Lovcen Hill Climb — Golf II, chase camera, MINIMAL HUD](docs/images/screenshots/lovcen-climb-0133.png) | ![Lovcen Hill Climb — Yugo cockpit, MINIMAL HUD](docs/images/screenshots/lovcen-cockpit-0133.png) |

| Stunt Speedway III — Samurai, loop approach, MINIMAL HUD | Rallycross — Golf II, quick race with three AI opponents, MINIMAL HUD |
|---|---|
| ![Stunt Speedway III — Samurai, loop approach, MINIMAL HUD](docs/images/screenshots/speedway-loop-0133.png) | ![Rallycross — Golf II, quick race with three AI opponents, MINIMAL HUD](docs/images/screenshots/rallycross-race-0133.png) |

![Stunt Speedway III — Niva, Retro Wire, CLEAN HUD](docs/images/screenshots/speedway-wire-0133.png)

*v0.13.3 in-engine captures, 1280×760, HIGH detail. Scenic views use staged starting positions; the race uses the normal starting grid. [Screenshot archive](docs/images/screenshots/README.md).*

## LAN multiplayer

Start the game on each computer using the same version. Choose **LAN MULTIPLAYER** in the garage. Host sets shared mode, stage, humans, AI, laps and difficulty; clients select JOIN, enter the displayed host IPv4 address, and choose their own cars. Host presses Enter once all human slots are connected and car selections acknowledged.

Try a mixed race without another computer:

```bash
python polyrally.py --host --mode race --stage adriatic_gp --players 1 --ai 3 --laps 1 --car golf
```

For a two-human, two-AI race:

```bash
# Host
python polyrally.py --host --mode race --stage polygon --players 2 --ai 2 --laps 3
# Client on the same PC; substitute host's displayed IPv4 on a second PC
python polyrally.py --join 127.0.0.1 --car niva
```

Use UDP 45621 only on a trusted local network. Do not port-forward it to the internet. Host F5 pauses/resumes, I opens/exits instant replay, R restarts and pauses, P saves the shared replay; Tab switches replay focus. U requests recovery. [Full LAN guide and test protocol](MULTIPLAYER.md).

## Documentation and development

| Guide | Purpose |
|---|---|
| [Manual](MANUAL.md) | Installation, controls and play |
| [Multiplayer](MULTIPLAYER.md) | LAN setup, controls, troubleshooting and tests |
| [Architecture](ARCHITECTURE.md), [Physics](PHYSICS.md) | Implementation and simulation |
| [Vehicles](VEHICLES.md), [Cockpit design](COCKPIT_DESIGN.md) | Vehicle and interface design |
| [Track design](TRACK_DESIGN.md), [Level design](LEVEL_DESIGN.md), [Track elements](TRACK_ELEMENTS.md), [World integrity](WORLD_INTEGRITY.md) | Stages, geometry and visibility |
| [Testing](TESTING.md), [Release review](RELEASE_REVIEW.md) | Evidence, benchmarks, acceptance |
| [Roadmap](ROADMAP.md), [Changelog](CHANGELOG.md), [Release notes](RELEASE_NOTES.md) | Current direction and release history |
| [Visual gallery](docs/images/README.md) | Diagrams, previews and genuine captures |
| [Contributing](CONTRIBUTING.md), [Security](SECURITY.md) | Development and responsible reporting |
| [Release process](PUBLIC_RELEASE.md), [Distribution](DISTRIBUTION.md) | Release and build instructions |

Run the local regression gate (no automatic CI runs):

```bash
python tools/release_check.py
python tools/release_check.py --full
```

The v0.13.3 automated regression suite passed 183 unit tests and all 16 full-gate checks. These include headless simulations and Pygame-stub control-flow tests, not real graphics, audio, FPS or multi-PC acceptance. See [Testing](TESTING.md) for evidence and limitations. The current renderer uses approximate depth ordering; some partial occlusion artifacts remain possible. LAN race venues are Rallycross and Coastal GP; no internet service, editor or calibrated wheel support yet.

## License and credits

Original project code and documentation: [MIT License](LICENSE), subject to third-party rights described in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Retro games and real vehicles are design inspirations only; their names identify those inspirations and no endorsement is implied. The original game assets are not included. Pygame and its dependencies have their own licenses. Source distribution is the default; native builds are experimental until tested and their bundled notices reviewed.

This software, including any pre-built executables, is provided "as is", without warranty of any kind, as specified in the [MIT License](LICENSE).
