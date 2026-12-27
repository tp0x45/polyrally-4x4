# Build and distribution

Source is the supported distribution format for the pre-1.0 project. See [README](README.md) and [Manual](MANUAL.md) for Linux, macOS, Windows and Raspberry Pi source execution. Native builds are candidates, not certified releases. PyInstaller is optional and is not a cross-compiler: build on the target OS and architecture. See its [manual](https://pyinstaller.org/en/stable/).

## Linux

In the project directory, `bash build.sh` creates a local virtual environment if necessary, installs Pygame and PyInstaller and generates `dist/polyrally-4x4`. Test the binary locally from a terminal before using `bash install_desktop.sh`. The optional launcher installs under `~/.local/bin` and `~/.local/share/applications`; it is not required to play from source. Native executables are not guaranteed to run on older distributions. Do not publish a binary before reviewing dependency licensing.

## macOS

Prefer running from source using native Python 3.12 for your architecture. An optional local experiment from an activated environment is `python -m pip install pyinstaller`, followed by `python -m PyInstaller --clean --onefile --name polyrally-4x4 polyrally.py`. The result is a command-line executable candidate under `dist/`, not a signed/notarized application bundle. Test on the intended macOS architecture; do not bypass OS security warnings for unknown downloads.

## Windows: local executable candidate

Install 64-bit Python 3.12. Open PowerShell in the repository:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
.\.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean --onefile --console --name polyrally-4x4 polyrally.py
.\dist\polyrally-4x4.exe
```

Console is retained for startup errors and host address diagnostics. Test the EXE on Windows, preferably a clean machine without Python. Verify solo play, audio, F1, LAN host/client, replay and data saving. An unsigned candidate may trigger OS reputation warnings; review the file and do not tell users to disable protection. No executable or installer is committed.

## Optional Windows release build

The single `.github/workflows/windows-build.yml` workflow is manual only. It builds from a version tag and attaches a ZIP to an existing **draft pre-release**, without Actions artifact storage. No push, tag, schedule or release event starts a build. The job has a 15-minute timeout and requires repository-content write permission to attach the package. Prepare the draft first, then run (example):

```bash
gh workflow run windows-build.yml --ref v0.13.3
```

The ZIP contains the portable EXE, project license, third-party notices, installed-package inventory, collected package license files and build provenance. It does not overwrite existing assets or publish the draft. Review the bundled native libraries and applicable distribution obligations, including LGPL requirements, before publication. Test on Windows where possible; explicitly identify any untested candidate. See [Release process](PUBLIC_RELEASE.md).

## Raspberry Pi

Use source on Raspberry Pi OS Desktop with system Pygame 2.5+ and the system-site-packages venv described in the manual. Pi 4/5, LOW detail, 800×600 and 30 FPS are starting suggestions only. No ARM binary is offered or validated.
