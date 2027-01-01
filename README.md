<!-- =============================================================================
HYDRA-UMC-SUITE - Desktop command center for several HYDRA-UMC servers at once
Copyright (C) JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
GPL-3.0-or-later - see LICENSE
============================================================================= -->

<p align="center">
  <img src="images/HYDRA_UMC_BANNER.svg" alt="HYDRA-UMC-SUITE banner" width="100%">
</p>

# 🖥️ HYDRA-UMC-SUITE

<p align="center">🇺🇸 <b>English</b> | <a href="README_spa.md">🇪🇸 Español</a> | <a href="README_fra.md">🇫🇷 Français</a> | <a href="README_ita.md">🇮🇹 Italiano</a> | <a href="README_deu.md">🇩🇪 Deutsch</a> | <a href="README_zho.md">🇨🇳 简体中文</a> | <a href="README_jpn.md">🇯🇵 日本語</a> | <a href="README_por.md">🇵🇹 Português</a></p>

### 🖥️ Multi-Controller Swarm Command Center for the HYDRA-UMC Platform

<p align="center">
  <img src="https://img.shields.io/badge/License-GPL%203.0--or--later-blue.svg" alt="GPL 3.0 or later">
  <img src="https://img.shields.io/badge/Language-Python%203.12-3776AB.svg" alt="Language">
  <img src="https://img.shields.io/badge/Framework-PySide6-41CD52.svg" alt="Framework">
  <img src="https://img.shields.io/badge/Graphics-OpenGL-5586A4.svg" alt="Graphics">
  <img src="https://img.shields.io/badge/Tests-85%20passing-2ea44f.svg" alt="Tests">
  <img src="https://img.shields.io/badge/Version-0.8.1.6-0f6cbd.svg" alt="Version">
  <img src="https://img.shields.io/badge/Maturity-functional-0F6CBD.svg" alt="Maturity">
</p>

---

**Honesty check - what actually runs today:** this app has never been used with a real controller or robot; what follows is checked with offline tests and simulated servers. It covers network discovery (concurrent subnet scan + real mDNS/Bonjour, `hydra_suite/net/discovery.py`), the live REST+WebSocket connection and swarm support (`hydra_suite/net/client.py`, `hydra_suite/app.py`), the 3D viewport's real forward kinematics for all 24 real robot models plus a primitive "Generic" fallback (`hydra_suite/render/`, numerically verified bit-for-bit against HYDRA-UMC STUDIO's own TypeScript FK), all 11 of 11 tool-attachment config panels, CAN-OTA/SPI-OTA flashing, and real MJPEG camera rendering are real and tested - 85 offline verify/smoke scripts under `tests/` (`python tools/run_offline_verifiers.py`, headless Qt via `QT_QPA_PLATFORM=offscreen`), all passing. The interface is Qt Quick only (`qt_suite.py`): all 46 panels of the navigation are real, working code, including the 3D viewport through a dedicated `OffscreenRobotRenderer`; the classic window was removed. What is explicitly NOT done yet, per this repo's own honesty convention: the URTC Tool Head/Advanced Expansion CAN-OTA tiers have no real hardware relay tunnel; and the swarm view, the combined mode (`combinedWith`), the path viewer and the check of versions have only been tried against simulated servers and a local test page, never against a real controller, a real robot or the live repository. The Trajectory panel now exports/imports through HYDRA-UMC STUDIO's own real `WORKS/*.json` format (`POST /api/upload-work`, `GET /<folder>/index.json`) - a point recorded here is a real, playable Work from either app. See [`docs/ROADMAP.md`](docs/ROADMAP.md) for the complete, itemized real-vs-deferred breakdown this paragraph summarizes, and `CHANGELOG.md` for exactly what has shipped so far.

---

> **Safety and security status:** this ecosystem is not a certified safety system. There is no hardware E-STOP path, no firmware-enforced limits or interlocks; motion commands have moved real machines only on a 3D printer and a pick and place machine (not on a CNC or a laser), and no stop here is a safety function; firmware images are checked with CRC-32 and an Ed25519 signature, and a release build refuses the published development keys (the URTC bootloaders behind the relay no longer take a shared key: the main board verifies an Ed25519 record against a table of public keys, and an expansion board installs an image only when the main board has confirmed that exact image to it); TLS and mutual TLS are optional and off by default; no custom board has been populated or tested yet. Read the [security baseline](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/SECURITY_BASELINE.md) and the [threat model](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/THREAT_MODEL.md) before relying on any statement here for the safety of a person.

---

## 📋 At a glance

| | |
|---|---|
| Version | `0.8.1.6` |
| Maturity | Functional |
| Tests | 85 (`python tools/run_offline_verifiers.py`) |
| Stack | Python 3.12 / PySide6 |
| Target | The PC of the person using it |
| On real hardware | Simulated only: tested against emulators, fakes or simulators; no run on real hardware is recorded for this version |

**Jump to:** [Overview](#-overview) · [Architecture](#-architecture) · [Features](#-features) · [Security & Safety](#-security--safety) · [Interfaces](#-interfaces) · [Configuration](#-configuration) · [Quick start](#-quick-start) · [Testing](#-testing) · [Troubleshooting](#-troubleshooting) · [Repository Structure](#-repository-structure) · [Related Projects](#-related-projects)

## 🚦 Project status

Each line is one part of this repository and the light says how far it is today. It is written from what the repository can show (tests, builds, runs), not from what is planned.

🟢 Done and verified · 🟡 Works, with known limits · 🟠 Partly done or not verified yet · 🔴 Not done or not working

| Area | State | What it means here |
|---|---|---|
| Software | 🟡 | Works for its main purpose; the honesty check of this README lists what is still missing |
| Tests | 🟡 | 85 automated tests recorded; the exact count, or a workflow that runs them on every change, is not confirmed yet |
| Real hardware | 🟠 | Simulated only: tested against emulators, fakes or simulators; no run on real hardware is recorded for this version |
| Interface and protocols | 🟡 | The routes or messages it offers are documented and tested with a client; not every client has used them yet |
| Integration | 🟠 | Its messages and routes are checked against the shared contracts of the SDK; it has not run together with the real equipment |
| Security | 🟡 | Access control, input limits or signatures are implemented and tested on a computer; nobody outside the project has reviewed them |
| Deployment | 🟠 | Published as a release; installing it on a clean machine is documented but not recorded |
| Stop and safety | 🟠 | The stop path and its limits are implemented and tested against simulators; they have never run on a real machine, and this is not a certified safety system |
| Languages and accessibility | 🟡 | The interface and its help are in eight languages; keyboard and screen-reader use has not been tested |
| Documentation | 🟢 | README in eight languages, checked against the manifest on every change |

## 🎯 Overview

**HYDRA-UMC SUITE** is a native Windows/Linux desktop application (Python
+ PySide6/Qt6) built as a mission-control center for a whole fleet of
[HYDRA-UMC](https://github.com/JuanenRac/HYDRA-UMC) controllers at once -
scan the local network (or add one manually, including through an
already-connected VPN tunnel to a HYDRA-UMC on a different physical
network), connect to as many as are found, and jog/monitor/reconfigure
any of them live, side by side, from one fullscreen industrial dashboard.

It speaks the exact same wire protocol
[HYDRA-UMC SERVER](https://github.com/JuanenRac/HYDRA-UMC-SERVER) exposes -
the same headless backend [HYDRA-UMC STUDIO](https://github.com/JuanenRac/HYDRA-UMC-STUDIO)'s
own browser UI talks to as just another client of it - see
[`HYDRA-UMC-SERVER/docs/REMOTE_API.md`](https://github.com/JuanenRac/HYDRA-UMC-SERVER/blob/main/docs/REMOTE_API.md)
for the full contract, added specifically to support this project. A
change made from SUITE shows up live in an open browser tab, and vice
versa - real bidirectional sync over a WebSocket, not a one-shot import/
export.

**Honesty note, matching the rest of this ecosystem's own documentation
convention:** this is a first real, working pass, not a finished product.
See [`docs/ROADMAP.md`](docs/ROADMAP.md) for exactly what's genuinely
implemented and verified end-to-end today vs. deliberately scoped out for
later. As of this pass, every real robot model this ecosystem supports has
real STL geometry and numerically-verified forward kinematics wired into
the 3D viewport (Parol6, Faze4, AR3, AR4, UR3e/5e/10e/16e/20, xArm6,
Lite 6, e.DO), plus a primitive-built "Generic" fallback for any model
without a dedicated mesh set.

## 🧩 Role in HYDRA-UMC

**HYDRA-UMC-SUITE** is the desktop command center of the cell for Windows and Linux: it finds every HYDRA-UMC-SERVER on the network (subnet scan and mDNS, or an address you type), connects to as many as you like and shows, jogs and configures their robots side by side in a Qt Quick interface with a 3D viewport. It is the desktop counterpart of STUDIO, speaks the same protocol, and decides nothing about safety: that stays on each server.

> **Platform:** where this README says CM5, it means the pilot bench that runs today; the target platform of HYDRA-UMC is an NVIDIA Jetson Orin NX 16 GB, a design that has not been built or tested.

## 🏛️ Architecture

<p align="center">
  <img src="images/architecture.svg" alt="HYDRA-UMC-SUITE architecture" width="100%">
</p>

## 🖼️ Screenshots

Captured on a test bench with made-up sample data and no real installation behind them.

<p align="center">
  <img src="images/screenshots/overview.png" alt="Overview" width="100%">
</p>

<p align="center"><em>Overview: the active controller, its system metrics and the list of robots with model, role, status and speed.</em></p>

<p align="center">
  <img src="images/screenshots/robot-control.png" alt="Robot control" width="100%">
</p>

<p align="center"><em>Robot control: live or simulated mode, the reservation buttons, the six joint sliders, playback and the tool accessories.</em></p>

<p align="center">
  <img src="images/screenshots/flasher-studio.png" alt="Flasher Studio" width="100%">
</p>

<p align="center"><em>Flasher Studio: pick the board and the robot slot, see the route the update takes, choose a firmware file and flash it over CAN.</em></p>

<p align="center">
  <img src="images/screenshots/tester-center.png" alt="Tester Center" width="100%">
</p>

<p align="center"><em>Tester Center: the status LED, the ring LED, the OLED mode, the persistence check, the self-test and the raw bus monitor of a board.</em></p>

<p align="center">
  <img src="images/screenshots/safety-limits.png" alt="Safety limits" width="100%">
</p>

<p align="center"><em>Safety limits: arming of the jog, the reservation rule and the jog and bed-temperature ceilings per robot model.</em></p>

## ✨ Features

### Visual Command Deck

The window has a persistent, game-console-inspired header using the official HYDRA-UMC icon and the deep navy/cyan language of HYDRA-UMC-UPDATER. It shows the product name, the live connection state and the version, and carries the global STOP button and the application menu (language, support bundle, keyboard shortcuts, About). Navigation to the panels is the left sidebar. It is not a simulated dashboard: every panel works on the real servers.

### 🛑 Global STOP

The **STOP** button is always at the top of the window, on every panel. One click, no confirmation: it calls `POST /api/stop-all` on every connected server and stops every robot, whoever reserved it. It shows the result: a green message when everything stopped, and a red one that stays until the next STOP when a robot did not stop, the stopped state could not be saved, or nothing confirmed the stop (**STOP NOT CONFIRMED**). If the server rate limits the call, the robots are stopped one by one. **F12** does the same from the keyboard (listed in **≡ > Keyboard shortcuts**); it is a bare function key, so it never presses a focused button and closes nothing.

### The Qt Quick interface

HYDRA-UMC SUITE has a single interface, written in Qt Quick (QML): a standalone `ApplicationWindow` (`assets/qml/Main.qml`) that `qt_suite.py` bridges to the unchanged `SuiteController`. It is the same pattern HYDRA-UMC-OS-REBUILDER, HYDRA-UMC-UPDATER, URTC-TESTER, URTC-FLASHER and HYDRA-UMC-EDITOR-URDF use, and the same shape as HYDRA-UMC-STUDIO: a navigation sidebar (a root menu plus the Industrial, URTC and HYDRA-UMC submenus, in `hydra_suite/nav_items.py`) and one content area that shows one of the 35 panels at a time. The 3D viewport and the previews are drawn by a dedicated `OffscreenRobotRenderer` (a separate `QOpenGLContext`, `QOffscreenSurface` and framebuffer, not Qt Quick's own `QQuickFramebufferObject`, which would force the whole interface off the Direct3D 11 backend Qt Quick uses by default on Windows onto OpenGL) with the same rendering code (`RobotGLRenderer`) and handed to QML as an image. The earlier classic window (a `QMainWindow` with dockable panels) was removed; everything it did lives in this interface, and `python main.py` starts it.

### Features

- **🔍 Network discovery** - a concurrent subnet scan (`GET /api/hydra-info`)
  and real mDNS/Bonjour (`_hydra._tcp`, the same service `server.ts`
  publishes and HYDRA-UMC-IOS-CONTROL already queries) run together for
  real HYDRA-UMC SERVER instances, deduplicated by host:port, plus manual
  add-by-address for anything neither can reach (a different subnet, a
  VPN tunnel, multicast blocked by the network).
- **🐝 Swarm connections** - connect to as many HYDRA-UMC servers
  simultaneously as you want, each with its own live WebSocket sync; pick
  which one is "active" for the other panels.
- **📊 Overview** - per-controller robot roster: model, role, online
  status, speed/acceleration, at a glance.
- **🦾 Robot control** - a slider per joint inside the range of the model, speed/acceleration sliders, play / pause / stop of the recorded trajectory, the tool (with a confirmation), the valves and the pumps, all writing back live as atomic commands. Step buttons (XYZ and base), home pose and reset (both ask first) work as in STUDIO.
- **💾 Copy of the settings** - the application menu saves the choices of this program and the settings of the server to a JSON file with every password and token replaced, and loads the choices of this program back (the server is not changed).
- **🔐 Reservations, safety limits and Live / Sim** - the Robot Control panel has an access bar: reserve or release the selected robot for this program (renewed while kept), see who holds the others and, as an administrator, take one over. Every reservation, release, jog arming and command carries the controller id this program chose when it started, and a refusal (another account, the same account elsewhere, a missing controller id, a jog that is not armed) reaches the screen with its own sentence. The size of a jog and the hottest heated-bed target are read from the server (`GET /api/safety-limits`) and checked before anything is sent; an administrator edits them by model in the **Safety limits** panel, together with the optional arming of the jog (off by default) and the mandatory controller id. Each robot has a **Live / Sim** switch (Live by default): in Sim nothing that moves the robot or switches something on leaves this program, while STOP always does. The joint sliders follow the range of the model, a Work with points outside it is refused with their list, a Work whose points the arm cannot reach is refused with those points and can be loaded scaled about the base of the robot, and switching the bed heater on asks first. Writes are conditional: each one carries the revision of the robot this program last saw (`If-Match`), and when someone else changed the robot in between the server answers 412, nothing is applied, the robot is read again and a notice says so (Standard checks reservations, the table and the one-off commands; Strict checks everything but STOP; Off checks nothing; the choice is under the list of reservations; STOP is never checked). The XY table jog is one atomic `table` command, the server pushes the reservations over the WebSocket so the panel stops polling while they arrive, and administrators read the append-only audit record, with its SHA-256 chain verified twice (by the server and here), under **Ecosystem > Audit record**. Administrators also create, change and delete the accounts of the server (administrator or operator) under **Ecosystem > Users**. The **Ecosystem > Server Admin** screen also sets who may use the local AI relay, whether the host information asks for a sign-in, TLS (with the fingerprint of the certificate) and the Bluetooth LE service of the server, each with where its value comes from. **Ecosystem > Submitted models** lists the models the URDF and STL editors submitted to the server and saves the URDF of one.
- **🩺 Ecosystem health:** under Ecosystem, a view with one card per service (state, reason, reported and expected version, time since it last answered), filters by state and by version drift, and notices when the TLS certificate of the server is about to expire or a service reports another version than its manifest. It reads `GET /api/ecosystem/health` of the server, which an administrator turns on in Server Admin; without it the view says so, and one service that does not answer never hides the others.
- **🗺️ Map of the ecosystem:** under Ecosystem, one tile per project grouped by family and coloured by what the scan and the probe of `GET /api/ecosystem/status` say (up, in error, down, unknown), with the totals, a filter by state, a search and a mark where a project reports another version than its manifest (when the health of the ecosystem is on). A switch, off until turned on, adds to every tile what the project has been tried on (nothing recorded, a computer, a simulator, the bench, real hardware) and its open gaps. It only reads.
- **🧰 Setup screens:** under Ecosystem, six screens that follow the configuration tabs of STUDIO: the installed versions (this Suite, the server and the programs next to it), the first-run checklist (what is done and the next step, read from the server), the sign-in security (the checks, the second step of the account and, for an administrator, the public state of the token signing keys with a rotation that needs a switch that is off every time the screen opens and a confirmation), the remote access (the address with its QR code, which kinds of app may find the server and "close all" with a confirmation), the state of the push notifications and the history (the connections and, for an administrator, the audit record). What could not be read is shown as not known and never as to do, and the server has no route that installs or updates anything, so apart from the access switches and the key rotation these screens change nothing.
- **🧊 Real 3D viewport** - OpenGL 3.3, real STL meshes, real forward
  kinematics for all 24 real robot models (numerically verified against
  HYDRA-UMC STUDIO's own TypeScript implementation, bit-for-bit identical
  results) plus a primitive-built "Generic" fallback - not a stylized
  placeholder for any of them.
- **📍 Trajectory points** - record the selected robot's live pose, jog
  back to any recorded point on demand.
- **🐝 Swarm view** (a switch, off by default) - *Swarm* in the navigation: one table with every robot of every connected server at once (where it is, live, simulated or offline, playing, who holds its reservation and with which robots it is combined), with filters and a search, a STOP for the whole swarm and one for each server; the limits are in `assets/swarm_view.json`.
- **🔗 Combined mode** (a switch, off by default) - in Robot Control, choose the robots that move together with the selected one (`combinedWith`): Play, Pause and Stop then act on them too, as in STUDIO; the list never repeats an id, never holds the robot itself and stops at the limit of the file.
- **🧭 Path viewer and check before Play** - the Trajectory panel draws the path from above, from the side, from the front and from a point of view that turns around it, moves and duplicates points, moves a point to a typed X, Y, Z (the joints come from the inverse kinematics; a position out of reach is refused) and sends them to the robot as its trajectory; with the switch *Check the path before Play and Send* on (on by default) Play and Send first show that path, the joints outside their limits and the steps that swing a joint too far, and ask (`assets/trajectory_view.json`).
- **🔄 Check of versions** (a switch, off by default) - *Ecosystem > Updates* compares this program and each connected server with the newest version in the manifest of its repository (the source HYDRA-UMC-UPDATER reads) and checks the API version each server speaks; it reads GitHub only when you press the button and installs nothing (`assets/update_check.json`).
- **🧭 One sidebar, one content area** - every panel is in one list on the left, in six groups that fold (Operate, Work, Equipment, Boards and firmware, Ecosystem, Administration) like the side menu of HYDRA-UMC-STUDIO, with the configuration as one entry whose tabs are in four groups; the earlier root menu with its submenus stays for two versions as the *Classic menu* choice of the Preferences. The window starts maximized with its native title bar, and **F11** toggles real full screen.
- **💾 Remembered servers and support bundle** - *Remember* is ticked by default when you add a server (untick it to keep nothing): its address, nickname and user name go to the configuration file and its password to the secure store of the operating system (Windows Credential Manager, macOS Keychain, the Secret Service of the Linux desktop) through `keyring`, never to the file; without a secure store the password is asked again. The application menu exports a zip for support with the versions, the server list and the client log, without passwords, user names or tokens.
- **🌐 8 languages** - English, Español, Italiano, Français, Deutsch, 简体中文,
  日本語, Português
  (same `language/*.lng` convention as URTC-FLASHER/URTC-TESTER), switch
  from the Language menu (takes effect after a restart).
- **📷 Cameras** - real per-controller camera roster (which cameras
  exist, their type, connected state, and a real USB/IP (RTSP) Source
  Type toggle with generic per-brand host/port/path/credential fields)
  synced with the real server the same way every other panel here is,
  plus real live video: the metadata is real end to end and each
  camera card renders the real MJPEG stream itself (HYDRA-UMC-
  VISION-STREAMER's own `stream serve`, proxied through HYDRA-UMC-
  SERVER's `GET /api/camera/:id/stream`) via a real JPEG SOI/EOI
  marker-scanning client (the same real approach HYDRA-UMC-ANDROID-
  CONTROL's own `MjpegStreamParser.kt` uses), verified against real USB
  and IP hardware.
- **🛠️ Tool-attachment config, all 11 of 11 panels** - CNC, Laser,
  Heated Bed, Vacuum Table, ATC (Automatic Tool Changer), XY Table,
  Rack Manager, Pick & Place, Kinematic Brain Stage, Flasher, and
  Tester - real feature parity with every one of HYDRA-UMC STUDIO's own
  tool-specific screens, each a faithful port (including the real,
  sometimes-quirky behavior STUDIO's own source has, reproduced on
  purpose rather than "fixed" here) with its own real headless test
  coverage. CNC/Laser/Heated Bed/Vacuum Table share one
  `moduleConfigComponent` implementation (STUDIO's own `CNC.tsx`/`Laser.tsx`
  are identical components apart from the module key); the other 7 each
  needed their own real, purpose-built panel. Heated beds and vacuum tables use STL in `render/module_rig.py`. PnP, CNC and laser use `render/pnp_rig.py`: 7 articulated meshes and 160 individual parts per independent machine directory. `OffscreenRobotRenderer` renders each assembly. See [machine assets](docs/MACHINE_ASSETS.md).
- **🔑 Two-step sign-in** - **Ecosystem > Server Admin** has a card for the account you are logged in with (off until its owner turns it on): a QR code of the otpauth address (drawn here by a small encoder that makes the same symbol as the web program), the key to type by hand with a copy button, the first code and the ten one-time recovery codes shown once. The server-credentials dialog has a field for the code of an account that has it on (kept in memory for that one sign-in, never saved), and **Ecosystem > Users** has a button that removes the second step of an account that lost its phone and its recovery codes.
- **Job dispatcher options in Server Admin** (administrators only): the switch and the robot map of the delivery of the stop requests (`jobDispatcher.stopRelay.enabled` and `robotMap`) and the two options of the replanning (`allowUnconfirmed`, `stopAckTimeoutSeconds`), which the server writes into the configuration file of the dispatcher (it needs `HYDRA_UMC_JOB_DISPATCHER_CONFIG`; the dispatcher is asked to read the file again, and reads it on its next start if it cannot). Switching the delivery on, or letting a job move to another robot without a confirmed stop, asks for a confirmation first.
- **Executor of the assigned jobs in Server Admin:** two switches, both off, as in STUDIO: run the jobs the job dispatcher assigns to the robots of the server (a dry run) and really move the robots (with a confirmation of its own).
- **Controller boards:** the Ecosystem health screen lists the last health frame the brain heard from each of the eight controller boards, with plain sentences for a board never heard and for a brain that does not answer; the panel and its switch in Server Admin are off by default.
- **Guided tours:** off until "Offer the guided tours" is turned on in the Preferences; then the application menu offers the Guided tour and the Ecosystem health screen the tour of that screen (cards with Back, Next, Close and "Do not offer tours again").
- **Planning and operation** (Ecosystem): the dry run of a plan (`POST /plan/simulate` of the semantic planner; it never executes anything, and an answer that claims it did is not shown), the estimates of the job dispatcher (when each unfinished job should start and end, with its range), the remaining useful life of a series of scores, a reader of the output of `train plan --json` of the updater (read from a file and only shown: nothing is installed from here) and the state of the window statistics of the data lake. They go through the relay of the server (only those exact requests), and a function whose service has its switch off says so.

---

### 🧩 Selectable vacuum tables

Choose one of six real STL models in Vacuum Table: 160 × 120, 230 × 210, 230 × 250, 232 × 217, 240 × 240 or 250 × 250 mm. Base thickness is 15 mm; total height with alignment walls is 16.2 mm. Width and length are editable in 5 mm steps (10–5000 mm). The footprint is scaled; thickness stays unchanged. Selecting a preset restores its original dimensions. Custom sizes synchronize through SERVER; scaled holes/channels are a visual layout, not a regenerated manufacturing STL. Selection preserves placement, pump and valve state; reset selects 160 × 120 mm and switches pump and valve off. Legacy/unknown model IDs display the first model. STUDIO and both SUITE interfaces use the same catalog and modelId in robot settings.

[Model guide, configuration and regeneration](docs/VACUUM_TABLE_MODELS.md).

### 🔥 Heated bed model

Four STL presets: 100×100, 200×100, 200×200 and 255×255 mm, all 5 mm thick. Width/length adjust in 5 mm steps (25–5000 mm); selecting a preset restores its dimensions without changing heating. Visual model only, not an electrical or manufacturing design.

[Heated bed model — STL / OpenSCAD](docs/HEATED_BED_MODELS.md).

### 🗄️ Configurable STL racks

STL rack: width and depth 40–1000 mm in 1 mm steps; 1–24 plates at a fixed 10 mm pitch. Dimensions are visual settings, not robot calibration.

[Configurable STL racks — STL / OpenSCAD](docs/RACK_MODELS.md).

### 🛠️ Independent machine models

Independent STL copies for JuanenPnP, JuanenCNC and JuanenLaser; LumenPnP stays original. Edit each model in its own folder. CAD dimensions are used; legacy size settings do not stretch the model.

[Independent machine models — STL](docs/MACHINE_ASSETS.md).

These original JuanenPNP / HYDRA-UMC assets and their SCAD sources use GPL-3.0; they are not Opulo machine CAD.

### Meshes from One Package

The 3D models are no longer in the repository tree (they weigh 221 MiB and are shared with HYDRA-UMC-STUDIO). `meshes.pack.json` pins the SHA-256 of one package (45 MB, published in HYDRA-UMC-MESHES) and of every mesh, and `python -m hydra_suite.mesh_pack` (`status`, `check`, `ensure`, `prepare`) brings `assets/meshes/` to that state. `python main.py`, `run.sh`, `run.bat` and `build_exe` fetch the package on the first run: an internet connection is needed once, then the package is kept in `~/.cache/hydra-umc/meshes` (or in `HYDRA_UMC_MESH_CACHE`) and reused. Without network, copy the package there or give its path in `HYDRA_UMC_MESH_PACKAGE`. The source is `auto` (the default), `local` (never downloads) or `download` (every mesh is checked by its hash), chosen in `mesh_pack.config.json` or with `HYDRA_UMC_MESH_SOURCE`. A package that does not match installs nothing and only `https` addresses are accepted; the built program carries the models inside. Messages in the eight languages. See [`docs/MESH_PACKAGE.md`](docs/MESH_PACKAGE.md). To keep a single library for STUDIO, the desktop app and the STL editor, point `HYDRA_UMC_LIBRARY_DIR` at one folder with the same layout (category / model / files): all three read it and the package never installs over it; unset (the default), each keeps its own folder.

## 🔒 Security & Safety

| Threat | Defence | Where |
|---|---|---|
| Passwords sitting in a settings file | Credentials go to the secure store of the system (Windows Credential Manager, Secret Service on Linux) through `keyring`; when the computer has no real store the program saves nothing instead of writing the password in clear | `hydra_suite/credentials.py` |
| A server that answers wrongly or hostilely | The answer of discovery must carry the required keys with the right types, and the client treats every reply as untrusted; a verifier feeds it hostile answers and checks that the app does not crash or accept them | `hydra_suite/net/discovery.py`, `tests/verify_hostile_server_answers.py` |
| Traffic read or a server impersonated on the network | The client uses `httpx`, which verifies TLS certificates, and the program has no switch to turn that off; TLS itself is optional on the server and off by default (Server Admin), so on a plain-HTTP LAN nothing hides the traffic | `hydra_suite/net/client.py` |
| A stop that waits or is lost | STOP is always in the header (and on F12), asks nothing and calls `POST /api/stop-all` on every connected server with a 2 s limit and one retry; a red message stays until the next STOP when a robot did not stop, the state could not be saved, or nothing confirmed the stop | `hydra_suite/net/client.py`, `qt_suite.py`, `tests/verify_stop_all.py` |
| An access option lowered by mistake (voice, MAVLink, Bluetooth, TLS...) | The Server Admin panel shows where each value comes from, locks what the server's environment sets, asks before a protection is lowered and keeps a warning on screen: a voice reply that repeats what was said, a recognizer confidence of 0, unsigned MAVLink messages, or MAVLink signing off | `hydra_suite/panel_logic/server_security.py`, `tests/verify_server_security.py` |
| A Work imported that the robot cannot reach, or a tampered audit record | A Work must fit the robot within a tolerance (5 mm by default, 0.5 to 50 mm in `work_reach_tolerance_mm`) or it is refused; the audit record can be checked as a hash chain, by the server (`?verify=1`) and by this program on what it received; the type filter and the detail of the `robot-motion` and `model-submit` entries have names in the eight languages | `hydra_suite/reach.py`, `hydra_suite/access.py` |

**What it never does:** decide safety or act as an emergency-stop path in hardware. Every limit, role and reservation is the server's; this app was never run against a real controller or robot.

## 🔌 Interfaces

| Topic or route | What it carries |
|---|---|
| `/api/*`, `/ws` | the REST and WebSocket protocol of HYDRA-UMC-SERVER, with the header `X-Hydra-Client: suite/<version>` so an administrator can allow or block this app on its own |
| `GET /api/hydra-info`, `_hydra._tcp.local.` | discovery: a subnet scan on port 3000 (1.5 s per host, 64 at a time) and mDNS (4 s), or an address you type, also through a VPN |
| `HYDRA_UMC_DATALAKE_URL` | optional address of HYDRA-UMC-DATALAKE for the telemetry panel |
| `hydra_suite/can_ota.py` | the CAN-OTA tiers of Flasher and Tester through the server (URTC and HYDRA-UMC), on a built-in simulation until real boards exist |
| `firmwareSignature` (hydra_suite_config.json) | path of the public key file and the switch (on by default) of the Ed25519 check of a firmware image on this computer before it is sent to the flashing service; an unsigned image or a bad signature is refused with the reason, and the page shows the fingerprint of the key and a warning when the check is off |
| F11, F12 | F11 toggles full screen; F12 sends the global STOP |

## ⚙️ Configuration

The program keeps a small `hydra_suite_config.json`: next to the program while that folder is writable (a portable copy, a source checkout), otherwise in the user's own folder (`%APPDATA%\HYDRA-UMC-SUITE` on Windows, `$XDG_CONFIG_HOME/hydra-umc-suite` on Linux). The access switches below belong to the server that Server Admin edits, not to this file.

| Variable | Default | What it sets |
|---|---|---|
| `language` | `english` | the interface language: english, spanish, german, french, italian, japanese, chinese or portuguese (`language/*.lng`) |
| `work_reach_tolerance_mm` | `5.0` | how far a point of an imported Work may miss the pose it asks for, from 0.5 to 50 mm |
| `HYDRA_UMC_DATALAKE_URL` | empty | the address of DATALAKE for the telemetry panel |
| `aiAccess` | `open` | who may use the local AI relay: `open` is any signed-in account, `admin` only administrators |
| `infoAuth` | off | ask for a sign-in on the read-only host information (metrics, process supervisor, ecosystem status) |
| `tls.enabled` | off (plain HTTP) | HTTPS and WSS with the certificate and key you name; the screen shows the fingerprint of the certificate in use |
| `ble.mode` | `off` | Bluetooth LE for phones near the server: `off`, `state` (publish the state only) or `commands` (also take commands); an unknown word means off |
| `ble.requireEncryption` | on | the command characteristic is written, and the state read, only over an encrypted link; only `off` in the variable turns it off |
| `mqtt.mode` | `off` | the MQTT bridge to the broker of the cell: `off`, `state` or `commands`, with its URL, prefix and users |
| `voice.includeHeardText` | off | a voice reply repeats what was said; that is personal data, so it is off, and in the variable only the exact word `1` turns it on |
| `voice.minConfidence` | `0.6` | the least confidence of the speech recognizer, from 0 to 1, to accept a request that starts a movement; 0 switches the check off, a stop is never held back, and a bad number in the variable is ignored |
| `mavlink.signingKeyFile` | empty (no signing) | MAVLink 2 signing of the UAV bridge: the path of a file with the 32-byte key (32 raw bytes or 64 hexadecimal characters); only the path is saved, never the key, and the bridge reads it when it starts |
| `mavlink.signingAllowUnsigned` | off | still accept messages that are not signed (a vehicle that does not sign yet); the screen warns while it is on |
| `swarm_view` | `false` | shows the swarm view (every robot of every connected server in one table); `true` turns it on |
| `combined_mode` | `false` | lets Robot Control choose the robots that move together with the selected one (`combinedWith`); `true` turns it on |
| `trajectory_preview` | `false` | makes Play and Send show the path and the problems of the trajectory first and ask; `true` turns it on |
| `update_check` | `false` | allows the check of versions of Ecosystem > Updates to read GitHub when its button is pressed; `true` allows it |

## 🚀 Quick start

Requires Python 3.12 or newer and, to do anything useful, a running HYDRA-UMC-SERVER (the Servers panel scans the network or takes an address).

```bash
python -m venv .venv                   # Windows: .venv\Scripts\activate - Linux: source .venv/bin/activate
pip install -r requirements.txt
python main.py                         # starts the app; F11 toggles full screen, F12 sends the global STOP
python tools/run_offline_verifiers.py  # every verifier under tests/, headless
```

The version is shown in **Help > About**. Building with `build_exe.bat` / `build_exe.sh` never changes it; only the explicit command `python tools/hydra_project_tool.py bump` does. See [`CHANGELOG.md`](CHANGELOG.md) for what changed in each version.

## 🧪 Testing

85 automated tests run with `python tools/run_offline_verifiers.py`. Each one is a verifier script holding many checks, not a single assertion; they need PySide6 and the other requirements, run under a headless Qt platform and never open a connection to a real server or robot.

The CI runs `HYDRA_UMC_CI=1 python tools/ci_validate.py`, which checks the manifest, the documents, the eight READMEs and the pictures.

## 🏗️ Build & Release

### Getting Started

### Requirements
- Python 3.12+ (the CI runs 3.12; also run locally on 3.14)
- A running [HYDRA-UMC STUDIO](https://github.com/JuanenRac/HYDRA-UMC-STUDIO) server to connect to

### Installation

```bash
python -m venv .venv
.venv\Scripts\activate      # Windows
# source .venv/bin/activate   # Linux

pip install -r requirements.txt
```

### Running

```bash
python main.py
```

Starts maximized at a 1280x800 minimum (per this app's own design spec)
- press **F11** to toggle between fullscreen and the maximized
window at any time, so it never actually traps you without an escape
hatch. Use the **Servers** panel to scan your network or add a HYDRA-UMC
SERVER by address.

Press **F12** at any time to send the global STOP (the **STOP** button in the top bar does the same).

### Technology Stack

- **UI framework:** PySide6 (Qt6) with Qt Quick (QML) - one interface, no custom docking framework reinvented
- **3D rendering:** PyOpenGL (core-profile GLSL shaders) + numpy-stl
- **Networking:** `httpx` (REST) + `websockets` (live sync), integrated
  with Qt's own event loop via `qasync` - no separate worker thread
- **Math:** NumPy (4x4 homogeneous transforms for forward kinematics)

### Building a standalone executable

Two paths, same result (`dist/HYDRA-UMC_SUITE.exe` on Windows,
`dist/HYDRA-UMC_SUITE` on Linux) - no Python installation needed to run
the output either way.

**Automated (recommended):**

```bash
build_exe.bat    # Windows
./build_exe.sh   # Linux
```

Each script creates/reuses `.venv`, installs `requirements.txt` +
PyInstaller into it, cleans any previous `build/`/`dist/`, compiles with
PyInstaller (bundling `assets/` and only the 4 Qt plugin subfolders this
app actually uses - `platforms`/`styles`/`imageformats`/`iconengines`,
not the whole PySide6 package, which is what keeps the result in the tens
of MB instead of hundreds), and copies `README.md`/`LICENSE`/`docs/` and
the editable `language/*.lng` files next to the executable rather than
freezing them inside it.

**Manual equivalent**, if you want to see/control every step yourself
(same commands the scripts above run):

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate      # Linux

pip install -r requirements.txt
pip install pyinstaller

python -m PyInstaller --onefile --windowed --noconfirm --name "HYDRA-UMC_SUITE" ^
    --add-data "assets;assets" ^
    --add-data "<PySide6 install dir>\plugins\platforms;PySide6\plugins\platforms" ^
    --add-data "<PySide6 install dir>\plugins\styles;PySide6\plugins\styles" ^
    --add-data "<PySide6 install dir>\plugins\imageformats;PySide6\plugins\imageformats" ^
    --add-data "<PySide6 install dir>\plugins\iconengines;PySide6\plugins\iconengines" ^
    --hidden-import qasync --hidden-import websockets ^
    --hidden-import PySide6.QtOpenGL --hidden-import PySide6.QtOpenGLWidgets ^
    --hidden-import OpenGL.platform.win32 ^
    main.py

# then copy README.md, LICENSE, docs/, and language/ next to dist/HYDRA-UMC_SUITE.exe
```

On Linux (see `build_exe.sh` for the exact, tested command), use `:`
instead of `;` as the `--add-data` separator, drop the
`OpenGL.platform.win32` hidden-import (Windows-only), drop `--windowed`,
and note the plugin path nests one level deeper there
(`<PySide6 dir>/Qt/plugins/platforms` vs. Windows's flat
`<PySide6 dir>\plugins\platforms`) - a packaging detail of the wheel
itself, not something either script chose. `HYDRA-UMC_SUITE.spec` at the
repo root is PyInstaller's own generated spec file from the last build -
safe to delete and regenerate, not hand-maintained.

### Verifying the installer

The Windows installer is not signed with Authenticode, so Windows SmartScreen may warn when you run it. Instead, a SHA-256 checksum (`.sha256`) and an Ed25519 signature (`.sig`) of the installer are published next to it in the release. Check them before running it: compare the checksum with `sha256sum` (or `Get-FileHash`), and verify the signature with `hydra-sign verify --pub PUBLIC.pem FILE` from HYDRA-UMC-TOOL-CLI, using the public key of the HYDRA release key. This is not a replacement for Authenticode, only a way to know the file is the one that was published.

## 🩺 Troubleshooting

| You see | Because | Do |
|---|---|---|
| The Servers panel finds nothing | The server is on another subnet, a firewall blocks port 3000 or mDNS, or the server is not running | Add the server by address (a VPN tunnel works too) |
| The password is asked again on every start | This computer has no real secure store, so the program saves no password | Install a Secret Service provider (Linux) or sign in on Windows; this is deliberate |
| The STOP message stays red | A robot did not stop, the stopped state could not be saved, or no server confirmed the stop | Read the message, check the robot, and press STOP again; it stays until the next STOP |
| An imported Work is refused | A point of the Work is farther than the tolerance from what this robot can reach | Pick another robot model or raise `work_reach_tolerance_mm` (up to 50) |

## 📂 Repository Structure

<p align="center">
  <img src="images/repository-structure.svg" alt="Repository structure of HYDRA-UMC-SUITE" width="100%">
</p>

<details>
<summary>Text version of the tree</summary>

```text
HYDRA-UMC-SUITE/
├── hydra_suite/                                                                                            source code
│   ├── models.py                                                                                           HydraState/ControllerView/RobotView/CameraView - thin, mutation-friendly views over the real settings.json shape
│   ├── app.py                                                                                              SuiteController - owns the swarm of connections, "active" selection, every panel talks to this
│   ├── i18n.py                                                                                             8-language KEY=Value loader (language/*.lng)
│   ├── can_ota.py                                                                                          Shared CAN-OTA/SPI-OTA transport (real port of STUDIO's own canOta.ts) - used by Flasher and Tester
│   ├── firmware_signature.py                                                                               Checks the Ed25519 signature of a firmware image on this computer before it is sent to the flashing service (key file named in the configuration)
│   ├── ed25519_verify.py                                                                                   Ed25519 (RFC 8032) signature verification in pure Python, no dependency
│   ├── logging_handler.py                                                                                  Routes Python logging into the Logs panel
│   ├── diagnostics.py                                                                                      Support bundle (zip with versions, servers and the log, credentials left out)
│   ├── net/                                                                                                REST, WebSocket client and discovery
│   ├── render/                                                                                             OpenGL viewport and kinematics
│   ├── robot_catalog.py                                                                                    Manufacturer and DOF metadata of the 24 robot models, kept in step by hand with STUDIO's
│   ├── access.py                                                                                           Controller id, reservations, safety limits read from the server, Live / Sim - no Qt, no network
│   ├── reach.py                                                                                            Where the tool of each model can be, inverse kinematics and scaling of Works - no Qt, no network
│   ├── credentials.py                                                                                      Remembered servers: the configuration file and the secure store of the operating system (keyring)
│   ├── joint_limits.py                                                                                     Range of each joint of the models that publish one
│   ├── nav_items.py                                                                                        The navigation: every screen in six groups, and the earlier root menu and submenus (classic menu)
│   └── panel_logic/                                                                                        What the panels need that does not depend on a window: tiers, defaults, MJPEG parsing, supervisor charts
├── .github/                                                                                                CI workflow, issue templates, PR template (generic, ecosystem-shared)
├── assets/                                                                                                 QML interface and robot meshes
├── language/                                                                                               english/spanish/french/german/italian/japanese/chinese/portuguese .lng files
├── docs/                                                                                                   documents of the project
├── tools/                                                                                                  project tools and CI checks
├── tests/                                                                                                  Real headless test suite (QApplication, no display needed) - one verify_*.py per panel/subsystem, plus kinematics ports and manual smoke tests that need a real running STUDIO server
├── installer/                                                                                              Platform packaging notes/assets
├── .vscode/                                                                                                Python interpreter path, launch configs, recommended extensions
├── images/                                                                                                 README banner and screenshots
├── main.py                                                                                                 Entry point - starts the Qt Quick interface (maximized, 1280x800 min; F11 toggles real full screen)
├── qt_suite.py                                                                                             Qt Quick front end - bridges the unchanged SuiteController to QML (all 33 panels)
├── verify_qt_suite_shell.py                                                                                Real, hardware/network-free Qt Quick shell check - deliberately kept outside tests/ (same reason as URTC-TESTER/URTC-FLASHER's own verify_qt_*.py), run with `QT_QPA_PLATFORM=offscreen python verify_qt_suite_shell.py`
├── requirements.txt                                                                                        pinned dependencies
├── hydra-umc.project.json                                                                                  Ecosystem manifest - version/family/parent, the source dashboard/updater/OS-REBUILDER read
├── bump_version.py                                                                                         explicit version bump
├── bump_manifest_version.py                                                                                Syncs hydra-umc.project.json's version to the native one (generic, copied verbatim across the ecosystem)
├── build-test.bat / build-test.sh                                                                          activates .venv and runs tools/build_test.py (the real test suite), non-mutating - never bumps the version or touches CHANGELOG.md
├── run.bat / run.sh                                                                                        Launches main.py through the venv
├── mesh_pack.config.json                                                                                   Where the 3D models come from: local (default), auto or download, with the address of the package
├── meshes.pack.json                                                                                        Sizes and SHA-256 of the mesh package and of every mesh it holds
├── HYDRA-UMC_SUITE.spec                                                                                    PyInstaller spec (see build_exe.bat/.sh below)
├── build_exe.bat                                                                                           One-shot Windows build -> dist/HYDRA-UMC_SUITE.exe
├── build_exe.sh                                                                                            One-shot Linux build -> dist/HYDRA-UMC_SUITE
├── CHANGELOG.md / CODE_OF_CONDUCT.md / CONTRIBUTING.md / SECURITY.md / SUPPORT.md / LICENSE / LICENSE.md   what changed in each version
└── test.sh                                                                                                 runs the tests
```

</details>

## 🗺️ Roadmap & Known limits

**Known limits today**

* The URTC Tool Head and Advanced Expansion tiers of CAN-OTA have no real relay tunnel to hardware; the chain runs on the built-in simulation.
* The path viewer and the check before Play place each point from its own x, y, z or from the first three joints of its model; the wrist joints are checked against their ranges but are not drawn.
* There are no screenshots in this README yet.
* This app was never run against a real controller or robot, and Qt Quick is its only interface: the classic window was removed.

**Next:** every novelty of STUDIO is ported here. See `docs/ROADMAP.md` for the itemized list of what is done and what is deferred.

## 🌍 Languages

This README and the documents of the repository exist in eight languages: English, Spanish, German, French, Italian, Japanese, Chinese and Portuguese (Portugal). They are written together and checked in the CI so that the eight files have the same sections and the same links.

## 🔗 Related Projects

This project is part of the HYDRA-UMC robotics ecosystem by the same author (JuanenRac / Electro Hobby 3D). Worth knowing about, since a request might actually be about one of these rather than this repository.

**Parent Project**
- **[HYDRA-UMC-SERVER](https://github.com/JuanenRac/HYDRA-UMC-SERVER)** — the real headless backend (REST/WebSocket) every control client actually talks to; this suite is a real client of its own API, network-discovering it over mDNS.

**Sibling Projects** — also talk to HYDRA-UMC-SERVER's own API, each their own client
- **[HYDRA-UMC-STUDIO](https://github.com/JuanenRac/HYDRA-UMC-STUDIO)** — web control dashboard with real-time multi-robot 3D visualization.
- **[HYDRA-UMC-ANDROID-CONTROL](https://github.com/JuanenRac/HYDRA-UMC-ANDROID-CONTROL)** — native Android control app with biometric login and a paired Wear OS companion.
- **[HYDRA-UMC-IOS-CONTROL](https://github.com/JuanenRac/HYDRA-UMC-IOS-CONTROL)** — iOS/iPadOS control app (SwiftUI) with real-time WebSocket sync.
- **[HYDRA-UMC-DSI](https://github.com/JuanenRac/HYDRA-UMC-DSI)** — native touch UI for the onboard 7" DSI touchscreen, embedded on the CM5 itself.
- **[HYDRA-UMC-BRIDGE-AMR](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-AMR)** — coordination boundary for AGV/AMR fleets via a VDA 5050 MQTT publisher (tested against an emulated fleet only).
- **[HYDRA-UMC-BRIDGE-CNC](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-CNC)** — high-level CNC-cell coordinator with GRBL status/control-byte access (tested against an emulator only).
- **[HYDRA-UMC-BRIDGE-DROIDS](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-DROIDS)** — coordination boundary for legged/humanoid droids, with a Boston Dynamics Spot command sender (tested against an emulator only).
- **[HYDRA-UMC-BRIDGE-LASER](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-LASER)** — laser-cell coordinator reading 3 key/enclosure/interlock GPIO signals (tested against a fake chip only; it cannot arm or fire a laser).
- **[HYDRA-UMC-BRIDGE-OPENPNP](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-OPENPNP)** — safe high-level board-flow coordinator for OpenPnP pick-and-place.
- **[HYDRA-UMC-BRIDGE-PRINTER3D](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-PRINTER3D)** — safe coordination boundary for Moonraker/Klipper 3D printers, with real gated job commands.
- **[HYDRA-UMC-BRIDGE-ROS2](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-ROS2)** — coordinator with a lazily imported rclpy ROS 2 transport (not yet run against a ROS 2 installation).
- **[HYDRA-UMC-BRIDGE-UAV](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-UAV)** — coordination boundary for camera-equipped UAVs, with a MAVLink command sender (tested against an emulator only).

**Directly Related**
- **[HYDRA-UMC-HIL-BRIDGE](https://github.com/JuanenRac/HYDRA-UMC-HIL-BRIDGE)** — hardware-in-the-loop router with a software collision interlock between simulation and real hardware (tested without real hardware); lets this suite drive the digital twin as if it were real hardware, swapping a live HYDRA-UMC controller for a hardware-in-the-loop bridge without changing anything else in the workflow.
- **[HYDRA-UMC-ORCHESTRATOR](https://github.com/JuanenRac/HYDRA-UMC-ORCHESTRATOR)** — integration hub with a real gRPC/Protobuf health-report contract and mission state machine; the swarm command center this suite ultimately answers to, coordinating fleets of HYDRA-UMC controllers at a level above what a single desktop session can reach.
- **[HYDRA-UMC-TOOL-CLI](https://github.com/JuanenRac/HYDRA-UMC-TOOL-CLI)** — fleet CLI with a real, stable exit-code contract, a genuine live client of HYDRA-UMC-SERVER's own API; offers the same DevOps feature set as this desktop suite from the command line, for scripting and headless environments.

**Also Part of the Ecosystem**

*Core Hardware & Platform*
- **[HYDRA-UMC](https://github.com/JuanenRac/HYDRA-UMC)** — the robot-arm motherboard design: NVIDIA Jetson Orin NX host + dual-core STM32H757 (the CM5 stays as the pilot bench), meant to orchestrate up to 8 tool arms over CAN-OTA/SPI-OTA (firmware at an early stage; no populated board yet).
- **[HYDRA-UMC-OS](https://github.com/JuanenRac/HYDRA-UMC-OS)** — reproducible Raspberry Pi OS product layer for the CM5: read-only agent, validated config/profiles, WiFi first-contact provisioning.
- **[HYDRA-UMC-SDK](https://github.com/JuanenRac/HYDRA-UMC-SDK)** — the shared JSON-Schema contract and software job-gate boundary every bridge validates its commands against (not a certified safety function).
- **[HYDRA-UMC-CONNECTOR-HUB](https://github.com/JuanenRac/HYDRA-UMC-CONNECTOR-HUB)** — declarative adapter-manifest registry and validator for external-machine connectors; extends the SDK's own contract idea to external machines without replacing the industrial-gateway projects.

*Core Backend & Clients*
- **[HYDRA-UMC-EDITOR-URDF](https://github.com/JuanenRac/HYDRA-UMC-EDITOR-URDF)** — desktop graphical URDF creator/editor that pushes finished models into STUDIO's own catalog.
- **[HYDRA-UMC-EDITOR-STL](https://github.com/JuanenRac/HYDRA-UMC-EDITOR-STL)** — desktop STL model editor for this app's own `assets/meshes/` library (and STUDIO's own mirror of it) - transform/replace/remove/add real parts, never permanently deleting anything.

*URTC Tool Platform*
- **[URTC](https://github.com/JuanenRac/URTC)** — firmware for the physical Universal Robot Tool Controller PCB, 25+ tool profiles over CAN bus.
- **[URTC-FLASHER](https://github.com/JuanenRac/URTC-FLASHER)** — desktop GUI flashing tool for URTC boards, CAN-OTA plus full-chip SWD/JTAG.
- **[URTC-TESTER](https://github.com/JuanenRac/URTC-TESTER)** — desktop live CAN-bus diagnostic tool for URTC boards, one panel per tool profile.
- **[URTC-WEB-STUDIO](https://github.com/JuanenRac/URTC-WEB-STUDIO)** — browser-based alternative to URTC-TESTER via the Web Serial API, no local install needed.
- **[URTC-GATEWAY](https://github.com/JuanenRac/URTC-GATEWAY)** — gateway in front of the URTC CAN bus: an allowed list of identifiers, a rate limit and a session key; software tested on a computer, not yet on a real bus.

*Vision AI Node (Hailo-8)*
- **[HYDRA-UMC-VISION-NODE](https://github.com/JuanenRac/HYDRA-UMC-VISION-NODE)** — integration hub for the Hailo-8 vision pipeline, with a real per-stage hardware-readiness check.
- **[HYDRA-UMC-DETECTION-HEF](https://github.com/JuanenRac/HYDRA-UMC-DETECTION-HEF)** — real compiled-model registry with Hailo-architecture/checksum safe-load verification.
- **[HYDRA-UMC-VISION-STREAMER](https://github.com/JuanenRac/HYDRA-UMC-VISION-STREAMER)** — real GStreamer pipeline + MediaMTX config generator with a real HailoRT integration boundary.
- **[HYDRA-UMC-VISUAL-SERVOING-API](https://github.com/JuanenRac/HYDRA-UMC-VISUAL-SERVOING-API)** — Position-Based Visual Servoing correction law with authorisation gated on the zone state; no camera pose estimation yet.
- **[HYDRA-UMC-SAFETY-ZONES](https://github.com/JuanenRac/HYDRA-UMC-SAFETY-ZONES)** — v0 zone-breach, calibration-freshness and E-STOP-request logic that takes object positions from a file; no detector feeds it and no physical E-STOP is wired to it yet.

*Cognitive AI Node (Hailo-10)*
- **[HYDRA-UMC-COGNITIVE-NODE](https://github.com/JuanenRac/HYDRA-UMC-COGNITIVE-NODE)** — integration hub for the Hailo-10 cognitive pipeline (LLM/VLA/voice orchestration).
- **[HYDRA-UMC-VLA-ENGINE](https://github.com/JuanenRac/HYDRA-UMC-VLA-ENGINE)** — real action-token encoding/decoding and trajectory generation for a Vision-Language-Action model.
- **[HYDRA-UMC-VOICE-UI](https://github.com/JuanenRac/HYDRA-UMC-VOICE-UI)** — real voice front-end (VAD + intent parser) with a bounded, confirmation-gated Watch relay.
- **[HYDRA-UMC-SEMANTIC-PLANNER](https://github.com/JuanenRac/HYDRA-UMC-SEMANTIC-PLANNER)** — real rule-based task decomposition and semantic error recovery over MCU error codes.
- **[HYDRA-UMC-DOCS-QA](https://github.com/JuanenRac/HYDRA-UMC-DOCS-QA)** — real stdlib-only TF-IDF document search over this ecosystem's own Markdown docs.
- **[HYDRA-UMC-LOCAL-TECHNICIAN](https://github.com/JuanenRac/HYDRA-UMC-LOCAL-TECHNICIAN)** — local, policy-gated AI maintenance technician for the ecosystem itself - observes, diagnoses and proposes fixes; the two highest risk levels are deliberately not implemented yet.

*Orchestration & Swarm*
- **[HYDRA-UMC-JOB-DISPATCHER](https://github.com/JuanenRac/HYDRA-UMC-JOB-DISPATCHER)** — real priority-based job queue with deduplication, over a real HTTP API.
- **[HYDRA-UMC-NODE-HEALING](https://github.com/JuanenRac/HYDRA-UMC-NODE-HEALING)** — real gRPC-based fleet health watchdog with retry/backoff and identity-mismatch detection.
- **[HYDRA-UMC-PATH-PLANNER-3D](https://github.com/JuanenRac/HYDRA-UMC-PATH-PLANNER-3D)** — real RRT-based 3D path planner with real obstacle/workspace collision validation.
- **[HYDRA-UMC-SWARM-SYNC](https://github.com/JuanenRac/HYDRA-UMC-SWARM-SYNC)** — real CRDT LWW-Element-Map state sync, property-tested for multi-cell convergence.

*Digital Twin & Simulation*
- **[HYDRA-UMC-TWIN](https://github.com/JuanenRac/HYDRA-UMC-TWIN)** — integration hub for the digital-twin engine, with a real version-compatibility sync contract.
- **[HYDRA-UMC-PHYSICS-REPLICA](https://github.com/JuanenRac/HYDRA-UMC-PHYSICS-REPLICA)** — real forward kinematics and joint-limit validation over a real URDF subset.
- **[HYDRA-UMC-SYNTHETIC-DATA-GEN](https://github.com/JuanenRac/HYDRA-UMC-SYNTHETIC-DATA-GEN)** — real procedural 2D scene generator with YOLO/COCO annotation export.

*Data & Analytics*
- **[HYDRA-UMC-DATALAKE](https://github.com/JuanenRac/HYDRA-UMC-DATALAKE)** — real sqlite3-backed time-series store with a real ingest/query HTTP API.
- **[HYDRA-UMC-ANOMALY-DETECTOR](https://github.com/JuanenRac/HYDRA-UMC-ANOMALY-DETECTOR)** — real FFT + statistical baseline anomaly detector with drift monitoring.
- **[HYDRA-UMC-PRODUCTION-REPORTS](https://github.com/JuanenRac/HYDRA-UMC-PRODUCTION-REPORTS)** — real OEE/availability calculation over DATALAKE history, with reproducible CSV export.
- **[HYDRA-UMC-TELEMETRY-COLLECTOR](https://github.com/JuanenRac/HYDRA-UMC-TELEMETRY-COLLECTOR)** — real CAN/WebSocket ingestion pipeline into DATALAKE, with sequence deduplication.

*Industrial Gateway*
- **[HYDRA-UMC-GATEWAY-INDUSTRIAL](https://github.com/JuanenRac/HYDRA-UMC-GATEWAY-INDUSTRIAL)** — integration hub relaying to industrial protocols, with a real command allowlist/backpressure layer.
- **[HYDRA-UMC-OPCUA-SERVER](https://github.com/JuanenRac/HYDRA-UMC-OPCUA-SERVER)** — real OPC-UA address space, verified with a real binary-protocol client session.
- **[HYDRA-UMC-MQTT-BROKER](https://github.com/JuanenRac/HYDRA-UMC-MQTT-BROKER)** — real MQTT broker with optional per-client authentication and topic ACLs.
- **[HYDRA-UMC-MTCONNECT-ADAPTER](https://github.com/JuanenRac/HYDRA-UMC-MTCONNECT-ADAPTER)** — real MTConnect `/probe` and `/current` XML endpoints with degraded-mode output.

*Complementary Tools & Ecosystem Operations*
- **[HYDRA-UMC-DASHBOARD-AI](https://github.com/JuanenRac/HYDRA-UMC-DASHBOARD-AI)** — Smart Summaries and Anomaly Highlighting panels over DATALAKE/ANOMALY-DETECTOR, with an honest statistical fallback.
- **[HYDRA-UMC-WATCH](https://github.com/JuanenRac/HYDRA-UMC-WATCH)** — WearOS companion app with haptic alert patterns and a paired-phone voice relay (not yet run on a physical watch).
- **[URTC-SMART-RACK](https://github.com/JuanenRac/URTC-SMART-RACK)** — firmware for a board-mounting rack with real tool-ID decoding and Smart Idle pre-heating logic.
- **[URTC-VISION-TOOL](https://github.com/JuanenRac/URTC-VISION-TOOL)** — firmware plus a real Python vision companion for a thermal/RGB inspection tool head.
- **[HYDRA-UMC-UPDATER](https://github.com/JuanenRac/HYDRA-UMC-UPDATER)** — administrative desktop tool that discovers, clones and updates every repo in this ecosystem.
- **[HYDRA-UMC-OS-REBUILDER](https://github.com/JuanenRac/HYDRA-UMC-OS-REBUILDER)** — Windows/Linux desktop tool that builds a ready-to-flash CM5 image pre-loaded with the ecosystem's most current versions, with Raspberry-Pi-Imager-style first-boot Wi-Fi/user/SSH configuration.
- **[HYDRA-UMC-OPS-AGENT](https://github.com/JuanenRac/HYDRA-UMC-OPS-AGENT)** — maintenance-incident coordinator: a low-privilege edge role collects a sanitized inventory/health snapshot, a control-plane role renders it read-only and asks an AI provider to suggest a diagnosis - never applies a patch or deploys anything.
- **[HYDRA-UMC-DEV-SERVER](https://github.com/JuanenRac/HYDRA-UMC-DEV-SERVER)** — reproducible development host (Raspberry Pi 5 / CM5) that stores the ecosystem's source and runs bounded build/test tasks under a durable queue; a dedicated dev role, explicitly not an operational CM5.

## 📚 Documentation

Where to read more:

* **[docs/ROADMAP.md](docs/ROADMAP.md)** — what's real and verified end-to-end today versus what's deliberately still out of scope.
* **[installer/README.md](installer/README.md)** — building the Windows `.exe` installer and the Linux `.deb` package.
* **[docs/MESH_PACKAGE.md](docs/MESH_PACKAGE.md)** — the 3D meshes as one package with a pinned checksum: sources `local`, `auto` and `download`, and the commands that check and fetch them.
* **[docs/MACHINE_ASSETS.md](docs/MACHINE_ASSETS.md)** — independent machine models: how a model is selected and who owns it.
* **[docs/RACK_MODELS.md](docs/RACK_MODELS.md)** — configurable input and output racks: configuration and compatibility.
* **[docs/HEATED_BED_MODELS.md](docs/HEATED_BED_MODELS.md)** — heated bed models: selection and dimensions of the four presets.
* **[docs/VACUUM_TABLE_MODELS.md](docs/VACUUM_TABLE_MODELS.md)** — vacuum table models: how to select one for a robot.
* [Security baseline of the ecosystem](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/SECURITY_BASELINE.md)
* [Threat model of the ecosystem](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/THREAT_MODEL.md)
* [Changelog of this repository](CHANGELOG.md)
* [License of this repository](LICENSE.md)

## 🤝 Contributing & Community

* Before a pull request run `HYDRA_UMC_CI=1 py -3 tools/ci_validate.py` (or `HYDRA_UMC_CI=1 python3 tools/ci_validate.py`): it must print `CI_VALIDATION=PASS`. Do not run `build.sh` or `build.bat` for this check; building is not a check.
* The eight READMEs are written from one source in HYDRA-UMC-DOCS; do not edit them by hand. Change the source and write them again with `tools/make_readmes.py`.
* Do not state in a README what has not run: say "simulated" or "not tried on hardware" where that is the truth.
* See [CONTRIBUTING.md](CONTRIBUTING.md), the [code of conduct](CODE_OF_CONDUCT.md), [SECURITY.md](SECURITY.md) and [SUPPORT.md](SUPPORT.md).

## 👤 AUTHOR

**JuanenRac (Electro Hobby 3D)** · electrohobby3d@gmail.com

## 📜 LICENSE

GPL-3.0-or-later - [LICENSE](LICENSE).
