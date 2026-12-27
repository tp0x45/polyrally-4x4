# Driver's Manual — v0.13.3

This is the current playing guide. For developer history see [Changelog](CHANGELOG.md) and [Testing](TESTING.md). Source-first pre-release; platforms other than Linux remain experimental until verified.

## Installation

Install Python **3.12 recommended** (code requires 3.10 or later; use a version for which Pygame is available). Download/extract the source ZIP or clone this repository using its GitHub Code → HTTPS URL. Open a terminal in the directory containing `polyrally.py`. For the tagged source release, use the [Releases page](https://github.com/tp0x45/polyrally-4x4/releases), or clone using `git clone https://github.com/tp0x45/polyrally-4x4.git`. No compiler, PyInstaller or GitHub account is needed to play from source if a Pygame wheel or OS package is available.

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

If the distro's Pygame is missing or too old, use `python -m pip install -r requirements.txt` inside the environment with a compatible wheel, or use a newer OS. Begin at 800×600, LOW detail and a 30 FPS cap (F9). Actual Pi performance is not yet measured. See the troubleshooting section below.


## Starting the game

In the garage, Up/Down selects a row, Left/Right changes its value, Enter confirms. Choose START DRIVE or LAN MULTIPLAYER. Choose Arcade or Balanced physics, automatic or manual transmission, car, stage, difficulty, opponent count, laps and ASSIST where applicable. Choose LOW and 800×600 on modest hardware. F9 changes the frame cap in play. After solo play, Esc returns to the garage (exit replay first).

![Cockpit 2.0 — offline procedural overlay preview](docs/images/previews/cockpit_0124.png)

## Controls

| Key | Action |
|---|---|
| U | Recover to recent safe position (timed runs +5 s, UNRANKED; Free Drive no penalty) |
| J | Toggle pink collision footprint debug overlay |
| Up / Down | Accelerate / brake; hold Down after stopping to reverse in automatic |
| Left / Right | Steering |
| Space | Handbrake; replay pause/resume |
| 1–7 | Duster, Panda, Niva, Defender, Yugo, Golf II, Samurai (restarts route) |
| E | Stock / Rally Tuned, in motion |
| Ctrl + Up (or B + Up) | Arcade boost while accelerating forward on ground; release to recharge |
| Shift + Up | Capture and approximately maintain current speed while both keys are held |
| D / L | Traction lock / low-range assistance where supported |
| M / N | Next location / next route (restart) |
| W | Surface override (restart) |
| T | Automatic / manual transmission |
| A / Z | Manual shift up/down |
| F1 / F2 / F3 / F4 | Cockpit / chase / automatic broadcast / helicopter |
| C | Cycle cameras |
| F8 | LOW / HIGH detail |
| F9 | Cycle frame cap: 60 / 120 / unlimited / 30 |
| F12 | Save a PNG screenshot locally |
| F10 | Performance monitor: mean, P95, P99, max, 1% low, slow-frame counts |
| F11 | Start / stop performance CSV capture |
| H | Cycle MINIMAL (default) / CLEAN / FULL HUD |
| V / S | Cycle Solid → Retro Wire → Debug Mesh / mute |
| P / I | Full buffered replay / recent 15 seconds; either exits replay |
| R | Restart route |
| Esc | Exit replay or return to menu; Esc in menu quits |

Joystick support remains basic first-device axis mapping; calibration and multi-driver input are future work. Keyboard assistance is bypassed during active analog steering/pedal input.

![Essential keyboard controls and assistance](docs/images/diagrams/driving_assist.svg)

*Concept illustration. To turn assistance on or off: return to the main menu with Esc (exit replay first if necessary), select ASSIST using Up/Down, change it using Left/Right, then select START DRIVE and press Enter. There is no in-drive assist toggle.*


### Driving HUD

MINIMAL starts with a compact translucent lower-left status panel and lower-right map. FULL adds detailed telemetry, stunt status, traction information and LAN standings. CLEAN hides the regular panels and map; race-start and host-pause cues remain available. F10 independently shows performance and network diagnostics. In cockpit view the supplemental panels sit just above the lower dashboard edge, and the speed/RPM overlay is omitted. Use H to clear the view on climbs or for screenshots.

![HUD placement schematic](docs/images/diagrams/hud_layout_0133.svg)

## Racing modes and stages

- **Quick Race:** up to three solo CPU rivals on supported main routes; countdown, ordered checkpoints and finish. Choose 1/3/5 laps on the Speedway, Rallycross main loop or Adriatic Coastal GP; other timed stages are point-to-point. AI uses the existing simplified solo controller. Stunt Park's alternate routes and Extreme Trail are solo.
- **Time Trial / Ghost:** one clean timed run, optional ghost from a compatible prior best; boost or live tune changes invalidate solo timed records. Ghosts have no collisions. Checkpoints must be crossed in order; missed gates and departures can invalidate a run.
- **Free Drive / Stunt Lap:** Stunt Park III has one continuous circuit. Press N to switch between the two routes. There are three ramps, two loops and wide gravel bends; no cross roads or connector alleys.

| Stage | Main challenge |
|---|---|
| Stunt Speedway III | 2.30 km, four ramps, two loops, two banked turns |
| Stunt Park III | 2.11 km, single road, three ramps, two loops |
| Rallycross | 1.11 km, mixed grip, low jump, optional sprint |
| Durmitor | 1.60 km, wet/snow surfaces, crest ramp |
| Adriatic Coastal GP | 2.68 km closed circuit, bridge, tunnel, gravel village |
| Lovćen | 1.56 km hill climb, serpentine and short descent |
| Skadar | 1.63 km, gravel and mud, two small ramps |
| Morača | 3.53 km canyon, two tunnels, bridge |
| Extreme Trail II | 0.83 km, rocks, mud, ford and low range |

![Current stunt circuits and banking](docs/images/diagrams/banking_park_0125.svg)

On Speedway pass all 22 directional gates and complete at least one jump and one loop per ranked lap. Follow the marked direction, enter loops in the left lane and exit right. Speedway A requires approximately 65 km/h, B 62 km/h; approach ramps in their marked direction. The left branch can repeat a loop: hold Left at the lower decision point and release before the decision to exit normally. The stunts use arcade assistance, not a real-world stunt model. On the 25° banked turns steer smoothly; banking helps but does not guarantee grip. Brake early for mud and snow. On Park follow the main road rather than looking for old cross routes.

![Loop and ramp geometry](docs/images/diagrams/stunt_geometry.svg)

## Keyboard assistance

ASSIST ON smoothly reduces throttle when speed, steering and surface grip indicate high cornering demand. It does not steer or brake. Shift + Up captures current forward speed; the PI-like controller varies throttle only, so speed can still fall on steep climbs or exceed target downhill. Release either key to cancel. Braking, handbrake, boost, reverse, airborne/loop motion and active analog controls cancel hold; release and re-press Shift to capture again after interruption. Ctrl + Up overrides assist/hold during Arcade boost. No Ctrl partial-pedal shortcuts are introduced. The assist menu setting can be switched off for direct keyboard throttle; Speed Hold remains available.

## 4×4 Extreme Trail II

Select **4X4 EXTREME TRAIL II** under STAGE (or press M until it appears). The menu automatically shows 4X4 TRIAL, regardless of your Quick Race selection; there are no opponents, ghost or boost. Native surfaces are locked, so W does not change the trail. Choose Niva, Panda, Defender or Samurai for a first drive. LOW and 4WD LOCK start enabled where the vehicle supports them; D/L toggle them, T switches transmission, A/Z select first, second, third, neutral or reverse manually. In automatic, Down brakes and holding it after stopping selects reverse as usual. First, second and third have nominal targets of 12, 24 and 40 km/h. Automatic third is available on easier links; technical sectors use first/second and lower sector targets (12–24 km/h). In manual mode third is selectable but the sector target still applies. The HUD shows the current soft target. Descents may exceed those targets; brake when necessary.

![Trail route and profile](docs/images/diagrams/trail_geometry.svg)

Follow the nine gates, pass through the ford, climb through mud, stay steady on the side slope and steer around the four deliberately placed rocks. If stuck, back up and choose a different line; U recovers, with the timed-run penalty, and R restarts. No winch or damage simulation. Timing starts when the car moves and freezes at the finish; missed gates/off-course runs are unranked. Medal targets (210/270/360 s) are provisional. On HIGH, water spray and impact feedback appear; LOW reduces effects. F1/F2 and replay cameras remain available. The wading model is a gameplay approximation, not guidance for real vehicles.


## Recovery and cameras

U returns a lost car to a recent safe position; it may be unavailable if occupied. Solo timed runs become unranked and receive five seconds; Free Drive has no time penalty. R restarts. J displays approximate collision footprints. F1–F4 select cockpit/chase/automatic TV/helicopter; cockpit temporarily uses a chase view through loops. H cycles MINIMAL/CLEAN/FULL HUD. S toggles sound. The dashboard is stylized, not a factory replica. V cycles Solid, Retro Wire and Debug Mesh.

## Solo replay

P opens the buffered replay (up to five minutes); I starts near the last 15 seconds. Space pauses, Left/Right rewind/fast-forward, Down plays half speed, Up normal speed. F1–F4 change camera. P/I/Esc return to live play. Solo replay is in memory; clean best-run ghosts are saved separately.

## LAN multiplayer

Use the same game version on all computers. Choose LAN MULTIPLAYER from the garage; host sets shared parameters and clients select JOIN, enter the host's displayed IPv4 and choose their own cars. Host starts with Enter after all required humans connect and selections are acknowledged. Free Drive supports Speedway, Park, Rallycross and Coastal GP; Quick Race with mixed human/AI slots supports Rallycross and Coastal GP. Two to four cars total for races. A one-human plus three-CPU race works on one PC.

```bash
python polyrally.py --host --mode race --stage polygon --players 1 --ai 3 --laps 1
```

For two humans and two CPUs:

```bash
# Host
python polyrally.py --host --mode race --stage adriatic_gp --players 2 --ai 2 --laps 3
# Client: replace loopback with host IPv4 on another PC
python polyrally.py --join 127.0.0.1 --car niva
```

Windows: replace `python` with `.\.venv\Scripts\python.exe` unless activated. Only the focused window receives keyboard input on a one-PC test. Use trusted LAN only; no internet port-forwarding. UDP 45621 by default. LAN uses automatic transmission; no mid-session join or host migration. Client-side prediction is not implemented.

| Control | LAN behavior |
|---|---|
| F5 / Pause | Host pauses/resumes everyone |
| I | Host opens/exits instant replay; clients see frozen live state |
| R | Host archives, resets grid and pauses; F5 resumes |
| P | Host saves last five minutes of shared replay |
| Tab | Cycle vehicle focus during replay |
| U | Request personal recovery; host checks safety and applies +5 s in race |
| Esc | Leave; live peer departure can end the session |

Space pauses replay, arrows change playback speed, F1–F4 choose camera. Offline playback: run `python polyrally.py --lan-replay PATH_TO_JSON` with a matching saved file; use quotes around paths containing spaces. See [Multiplayer](MULTIPLAYER.md) for the complete test protocol, CLI options and diagnostics.

## Saved data and performance

The current game uses the same per-user data directory on all platforms: `Path.home() / '.local/share/polyrally-4x4'`. On Windows this is normally `%USERPROFILE%\.local\share\polyrally-4x4`; on Linux/macOS/Pi it is `~/.local/share/polyrally-4x4/`. It is outside the source tree. Includes `records.json`, `ghosts/`, `lan_replays/`, `screenshots/` and `performance/`. Back up this folder before deleting or testing corrupted data. Do not publish it wholesale.

F10 shows rolling frame times and network metrics in LAN. F11 starts/stops a bounded CSV capture; F12 saves a game screenshot. Compare the same stage, camera, car, resolution, detail and rival count, with audio separately controlled. Use `python tools/analyze_performance.py PATH_TO_CSV` for analysis. Do not treat headless benchmark time as real FPS. See [Testing](TESTING.md).

## Troubleshooting

| Symptom | Action |
|---|---|
| No Python / wrong interpreter | Check `python --version` in the venv or `py -3.12 --version` on Windows. Use Python 3.12 and a Pygame-compatible architecture. |
| No module named pygame | Run `python -m pip install -r requirements.txt` inside the venv; on Windows use the explicit venv interpreter. |
| Linux externally-managed Python | Use a venv; do not use sudo pip or override system package protection. |
| No Pygame wheel / build fails | Prefer Python 3.12 and a matching wheel. On Debian/Pi, use the OS Pygame package (2.5+) and a `--system-site-packages` venv. On macOS install native Python; consult [Pygame installation guide](https://www.pygame.org/wiki/GettingStarted). |
| Linux SDL/GLX problem | Try `python polyrally.py --software-safe`; does not guarantee a driver fix. No GPU/CUDA change required. |
| Slow graphics | Choose LOW / 800×600 in garage, F9 30 FPS, reduce opponent count, test audio off with S. |
| Client cannot join | Same version, correct IPv4/port, trusted network, no client isolation. Permit inbound UDP 45621 only from trusted local subnet on host. Windows firewall: allow private network only if prompted. macOS: check firewall permission for Python/game. No port forwarding. |
| Host shows only loopback | On Linux use `hostname -I`, Windows `ipconfig`, macOS network settings, Pi `hostname -I`; choose address on client subnet. |

The Linux source path is the primary target. macOS, Windows, and Pi have not been hardware-validated; please report Python/Pygame/OS/architecture with reproducible issues. Optional native packaging: [Distribution](DISTRIBUTION.md).
