# HYDRA-UMC SUITE - Roadmap / Honest Scope Statement

What's real today vs. deliberately left for a future pass, matching this
ecosystem's own established documentation convention of not overstating
what's implemented. Every item below is a genuine gap, not a hidden bug -
each one is a scoped, well-understood next step, not a redesign.

**Why login exists in `net/client.py` at all:** HYDRA-UMC-SERVER requires a
bearer token (`POST /api/login`) on settings reads and writes, robot commands
and the `/ws` upgrade, so nothing works until login succeeds. The credentials
are always typed by the operator (a server found by the scan is listed but not
logged in to until then); a rejected login is not retried, an expired access
token is renewed through `/api/refresh`, and the WebSocket carries the token as
the `hydra.bearer` subprotocol (never in the address).

The WebSocket connection allows messages up to 128 MB: the server sends the
FULL settings tree (1.6MB+ on a populated swarm, and only grows with more
robots/trajectory points) as the first message on every connect, which exceeds
the `websockets` library's own default 1 MiB limit (a cap that low closes the
connection with code 1009 before any state arrives), while a finite ceiling
keeps a broken or hostile server from exhausting the PC's memory. The real fix
for the payload size is a smaller wire format server-side.

File names in older entries (`robot_control.py`, `trajectory_panel.py`, `cameras_panel.py`, `module_config_panel.py` and their checks) belong to the earlier widget interface; today those screens are in `qt_suite.py` and `assets/qml/Main.qml`.

## ✅ Real and verified end-to-end

- **Global STOP** (`hydra_suite/net/client.py` `HydraConnection.stop_all()`,
  `hydra_suite/app.py` `SuiteController.stop_all()`) - the **STOP** button in
  the header of the window, plus the
  application-wide **F12** shortcut, call `POST /api/stop-all` on every
  connected server: one click, no confirmation, every robot, reservations of
  other accounts ignored. It is sent at once with a 2 s timeout and retried
  once; a rate limited call (429) falls back to the per-robot `stop`. A clean
  result hides itself; a failed robot, an unsaved stopped state or a stop that
  nothing confirmed stays on screen in red until a later STOP confirms.
  Covered by `tests/verify_stop_all.py`.

- **Network discovery** (`hydra_suite/net/discovery.py`) - two independent
  paths running CONCURRENTLY, deduplicated by (host, port): a brute-force
  concurrent subnet scan hitting `GET /api/hydra-info` on every candidate
  host (the guaranteed fallback - works even where multicast doesn't), and
  real mDNS/Bonjour discovery (`discover_mdns()`, via the `zeroconf`
  package) against the actual `_hydra._tcp` service `server.ts` publishes
  (`bonjour-service`, `setupDiscovery()`) - near-instant when multicast
  delivery works, same service name HYDRA-UMC-IOS-CONTROL's own
  `discovery.dart` already queries. Every mDNS hit is still verified with
  the same real `GET /api/hydra-info` probe the subnet scan uses before
  being trusted - resolving a name is not the same as confirming a real
  server answers there. Both paths tested against a real running
  HYDRA-UMC STUDIO server. Identifies a real server by the *shape* of that
  endpoint's JSON payload (`remoteApiVersion`, `appVersion`, `hostname`,
  `controllerCount`, `robotCount` all present together), not by matching
  its `product` field against a fixed string - that field is actually the
  server's own user-editable display name (Config > Identity in the
  browser UI, defaults to "HYDRA-UMC STUDIO" only until renamed), so a
  literal-string check would stop recognizing any server the owner had
  ever renamed while still finding it fine by typing its IP in manually
  (which never checks that field at all).
- **Live connection** (`hydra_suite/net/client.py`) - REST read/write +
  WebSocket live sync, implementing
  [`HYDRA-UMC-SERVER/docs/REMOTE_API.md`](https://github.com/JuanenRac/HYDRA-UMC-SERVER/blob/main/docs/REMOTE_API.md)
  exactly (moved there from HYDRA-UMC-STUDIO's own docs/ when the headless
  backend was split out into its own repository - the contract itself
  didn't change, only which repo documents/hosts it). Verified: connects, receives real state (8 robots), pushes a
  joint change, receives the broadcast echo correctly suppressed. Per-server
  login success/failure is surfaced in the Server Browser panel (a distinct
  "Login failed" row status with the server's own rejection detail as a
  tooltip), not just logged silently - and username/password are editable
  per-server there too, both before and after adding a server.
- **Swarm support** (`hydra_suite/app.py`'s `SuiteController`) - holds an
  arbitrary number of simultaneous `HydraConnection`s, one per added
  server, with one "active" for the other panels to show. Connection and
  login status are broadcast for every server in the swarm, not just
  whichever one happens to be active, so the server list stays accurate
  for servers you aren't currently looking at too.
- **3D viewport** (`hydra_suite/render/`) - real forward kinematics for
  ALL 24 real robot models (`kinematics.py`'s own `ROBOT_REGISTRY`) -
  Parol6, Faze4, AR3, AR4, UR3e/5e/10e/16e/20, xArm6, Lite 6, e.DO, Gen3
  Lite, M-710iC, SO-ARM100, Gen2, PiPER, Z1, ViperX 300, WidowX 250,
  Koch v1.1, UR3/UR5/UR10 classic, numerically verified to match
  HYDRA-UMC-STUDIO's own TypeScript FK bit-for-bit: UR5e matches to
  849.7401073213356mm for its fully-extended horizontal reach, and
  Parol6/Faze4/AR3/AR4's "quaternion family" engine
  (`quat_family_link_transforms()`, arbitrary per-joint axes) matches the
  real TS output to 0.000000mm error across 3 test poses each
  (`tests/verify_all_kinematics.py`) - driving real STL meshes (`mesh.py`,
  the exact same files as HYDRA-UMC-STUDIO's own `public/models/<robot>/`)
  through a real OpenGL 3.3 core-profile shader pipeline (`viewport.py`).
  A 25th entry, "Generic (6-DOF)", has no STL at all - a primitive-built
  cylinder/box rig (`generic_rig.py`) ported 1:1 from HYDRA-UMC-STUDIO's
  own `GenericRobotArm.tsx`, for any robot with no dedicated mesh set.
  Verified with actual GL context creation, shader compile/link, and real
  paint passes for one robot from each of the 3 render families (UR5e,
  AR3, Generic) on this machine's real GPU driver
  (`tests/smoke_test_viewport.py`), not just unit-tested math. VBOs are
  built once per mesh and cached (never rebuilt per frame), uniform
  locations are resolved once at link time rather than re-queried by name
  on every draw call, and the viewport only schedules a repaint when the
  robot it's actually showing has a genuinely different pose than what's
  already on screen - not on every WebSocket push from anywhere else in
  the swarm, which is what made the view visibly laggy on a busy multi-robot
  server even though nothing about the displayed robot had changed.
- **Live 3D preview for all 5 tool-attachment modules that have one on
  STUDIO's own side** - CNC/Laser/Heated Bed/Vacuum Table
  (`render/module_rig.py` + `render/viewport.py`'s
  `set_attached_module()`, a real port of STUDIO's own per-panel
  `SharedModule3DView.tsx`: real STL for the six vacuum table models;
  detailed STL for heated beds; independent CNC/Laser STL assemblies)
  and Pick & Place
  (`render/pnp_rig.py` + `set_attached_pnp()`, a real port of STUDIO's
  own `LumenPnPRig.tsx`: 7 articulated groups plus 160 individual STL parts
  in independent `lumenpnp/` and `juanenpnp/` directories, posed through a Cartesian-gantry chain,
  not primitives). Both modes are drawn by the preview of the owning panel (an
  `OffscreenRobotRenderer` image), live-updating on
  enable/disable and on relevant edits (footprint/model for heated beds and
  vacuum tables; X/Y/Z/nozzle1/nozzle2 for Pick & Place). CNC/Laser now retain
  authored CAD dimensions; legacy size settings do not stretch these assemblies.
  Vacuum Table also has a dedicated real STL preview in the Qt Quick panel.
  See [Vacuum table models](VACUUM_TABLE_MODELS.md).
  See [Independent machine models](MACHINE_ASSETS.md) for editing the variants.
- **Jog controls, Overview, Server Browser, local trajectory point
  recorder** - all read/write against the real live state of whichever
  server is active.
- **One Qt Quick interface** - a navigation sidebar (every screen in one list
  of six groups that fold, the configuration as one entry with its tabs in four
  groups; the earlier root menu with its submenus is the classic menu of the
  Preferences) and one content area for all the panels (the earlier classic window with dockable `QDockWidget`s was
  removed; floating and splitting panels is not offered). The application menu
  holds the language, the support bundle, the keyboard shortcuts and About.
- **Reservations, safety limits and Live / Sim** - the controller id of this
  program travels with every claim, release, jog arming and command; the
  refusals of the server (other account, other controller, controller id
  required, jog not armed) are told apart; the size of a jog and the heated-bed
  ceiling are read from `GET /api/safety-limits` and checked before sending; an
  administrator edits them in the Safety limits panel; a robot in Sim sends
  nothing that moves it. Covered by `tests/verify_access.py`,
  `tests/verify_access_network.py`, `tests/verify_bridge_access.py` and
  `tests/verify_qml_panels.py`.
- **Remembered servers** - address, nickname and user name in the configuration
  file, the password only in the secure store of the operating system
  (`keyring`); off by default. Covered by `tests/verify_credentials.py`.
- **All 11 of 11 tool-attachment config panels** - CNC, Laser, Heated
  Bed, Vacuum Table, ATC (Automatic Tool Changer), XY Table, Rack
  Manager, Pick & Place, Kinematic Brain Stage (the controller-level
  gantry/heated-bed/ATC-revolver/conveyor/endstops/fans/pumps/valves
  state), Flasher, and Tester - real feature parity with every one of
  HYDRA-UMC-STUDIO's own tool-specific screens, each a faithful port of
  its real behavior (including STUDIO's own occasionally quirky
  behavior, reproduced on purpose rather than "fixed" here), each with
  its own real headless test coverage. See `README.md`'s own Features
  section for the per-panel breakdown.
- **CAN-OTA/SPI-OTA flashing and diagnostics** (`hydra_suite/can_ota.py`,
  a real port of HYDRA-UMC-STUDIO's own `src/lib/canOta.ts`) - `mock`
  transport simulates the whole protocol client-side (page-by-page
  flash progress, self-test, a raw CAN bus monitor); `hardware`
  transport reaches a REAL path for the Kinematic Brain and Robot
  Controller Board tiers via a new `HydraConnection.canota_request()`
  (`net/client.py`) against `HYDRA-UMC-SERVER`'s own
  `/api/hardware/canota/*` routes - the URTC Tool Head/Advanced
  Expansion tiers have no real relay tunnel yet on either client, an
  honest boundary reproduced from STUDIO's own source, not a gap
  specific to this app.
- **Real IP (RTSP) camera support alongside USB** - each camera's own
  Source Type toggle (USB / IP), with real, generic per-brand RTSP
  fields (host/port/path/credentials) - matches
  `HYDRA-UMC-VISION-STREAMER`'s own `CameraConfig(source_type=...)`
  one-to-one, plus real live MJPEG rendering (`iter_mjpeg_frames()`,
  `cameras_panel.py`) - a real client for the same proxied stream,
  scanning raw bytes for JPEG SOI/EOI markers directly (the same real,
  proven approach `HYDRA-UMC-ANDROID-CONTROL`'s own
  `MjpegStreamParser.kt` uses) rather than parsing the multipart
  boundary. Verified against a real local HTTP server serving a real
  multipart stream, including an oversized/corrupt frame being skipped
  without killing the feed.
- **Atomic per-command sync** (`POST /api/robot/:id/command`,
  `robot_control.py`) - jog (the joint knob/slider), speed/acceleration,
  and now play/pause/stop/tool/valve/pump all send this way instead of
  `push_state()`'s own full read-modify-write, matching what the Android
  app and HYDRA-UMC-STUDIO's own RobotDetail.tsx already do for these
  exact same controls. Play is disabled with nothing real in the
  robot's own server-synced `recordedPoints` to replay - the same
  `recordedPoints.length === 0` guard RobotDetail.tsx's own handlePlay()
  applies (this app's own `trajectory_panel.py` is a separate, local-only
  point list that never reaches that field - see its own header).
  "Valve"/"pump" here are the robot's own 2 generic ones
  (`RobotView.valves`/`.pumps`, the manual-control I/O tab) - a
  genuinely separate field from a tool-attachment module's own
  `pumpActive`/`valveActive` (e.g. VacuumTablePanel's), which still
  writes via `push_active_state()` and is not part of this item.
  Confirmed with the owner: these really are two separate
  real concepts, not a naming accident - a robot's own head/tool can
  need one or several valves/pumps depending on which real tool is
  attached, and a robot's own table can independently carry (or not)
  something that needs one too, like a vacuum table sitting on top of
  the XY table. `RobotView.valves`/`.pumps` being fixed at exactly 2
  is itself a real, known simplification of "however many the actual
  attached head needs" - not redesigned here; a real per-tool-head
  valve/pump count (server.ts's own `robot.valves[]`/`robot.pumps[]`
  arrays included, not just this app) is separate, larger, unscoped
  work for whenever a real head that needs more than 2 shows up. Real
  coverage of what IS built today: `tests/verify_robot_control_panel.py`
  (a real `HydraConnection` with `httpx.AsyncClient.post` monkeypatched,
  asserting the exact command name and params each control sends).
  "Enable"/"disable" from earlier drafts of this item was never really
  an atomic-endpoint concept - server.ts has no such case; every
  tool-attachment module's own enable/disable already goes through
  `module_config_panel.py`'s own `_on_enable()`, unrelated to this gap.
- **Trajectory file format parity with HYDRA-UMC-STUDIO's own WORKS/
  library** - `trajectory_panel.py` now exports its recorded points as a
  real HYDRA-UMC-STUDIO `WORKS/*.json` file (`HydraConnection.save_work_file()`,
  `POST /api/upload-work` - the exact same call RobotDetail.tsx's own
  `handleSaveWorkFile()` makes, including the server's own `index.json`
  bookkeeping) and imports one back (`fetch_works_index()`/
  `fetch_work_file()`, `GET /<folder>/index.json` and
  `GET /<folder>/<file>.json`). The points this panel records are
  already in that format's native-joints shape (`j1..j6`), so no
  Cartesian conversion is needed on export; import skips any point that
  is Cartesian-only (`x/y/z/a/b/c` with no joint values) since this
  panel has no inverse-kinematics engine to jog back to one. The real,
  per-robot folder path resolves the same way HYDRA-UMC-STUDIO's own
  RobotDetail.tsx does: `settings.worksPaths[robot.id]` if configured
  from Config, else `WORKS/<robot name, whitespace stripped>`.

- **Swarm view, combined mode, path viewer and check of versions** - each
  behind a switch that is off until the operator turns it on (kept in
  `hydra_suite_config.json`; the limits are in `assets/swarm_view.json`,
  `assets/trajectory_view.json` and `assets/update_check.json`). The swarm
  view lists every robot of every connected server at once, with a STOP for
  the whole swarm and one for each server. The combined mode edits
  `combinedWith` through the `combine` command. The path viewer draws a
  trajectory from three sides and, with its switch on, Play and Send show the
  joints outside their ranges and the steps that swing a joint too far first;
  a point is placed from its own x, y, z or from the first three joints of
  its model, and the wrist is checked but not drawn. The check of versions
  compares this program and each server with the manifest of its repository
  and checks the API version, reading GitHub only on a button press. Verified
  against simulated servers and a local test page by
  `tests/verify_swarm_and_trajectory.py`; none of it has met a real
  controller, a real robot or the live repository.

## 🚧 Deliberately out of scope this pass

- **VPN-tunnel-specific UI** - deliberately NOT built as a separate
  feature. A VPN tunnel just makes a remote host reachable as if it were
  local - the existing "Add server by address" manual entry in the
  Server Browser panel already works through any tunnel that's already
  up, no VPN-aware code needed. If a real VPN-management need shows up
  later (bringing a tunnel up/down from inside the app, not just using
  one that's already connected), that's a genuinely separate feature to
  scope then, not something this pass silently half-built.
- **Real BLE/Bluetooth transport** - not applicable to SUITE (a desktop
  app reaching a HYDRA-UMC over the network) - see the 2 mobile control
  apps' own `docs/ARCHITECTURE.md` for that transport's own status.
