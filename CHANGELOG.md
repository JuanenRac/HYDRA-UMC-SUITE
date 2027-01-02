# Changelog

## [Unreleased]

### Added

- **The screen says when the server has stopped answering** ("No answer from the server for N s"): the server is pinged every second, since it only sends data when something changes. `link_age_warning_s` in the configuration file sets the limit (3 s; 0 turns it off).
- **Sign out** of a server without removing it from the list: the session ends on the server and the saved password is forgotten.
- The System Supervisor samples can be saved to a CSV file.
- Errors nothing caught are written to `hydra_suite_error.log` next to the settings (`error_log_enabled`, on).
- The program packages carry `THIRD_PARTY_LICENSES.txt`, the licences of the libraries inside them.
- The rows and areas that only took the mouse (trajectory points, work files, camera media, firmware assets, catalog models, the tester LED and the copy button of the logs) now also take the keyboard.

### Changed

- The Spanish texts use one form of address.
- The test workflows run once per change, and the coverage is measured by one of them only.

### Security

- **A check of the Qt shell no longer carries a camera password that was really in use:** it is replaced by a made-up one. The old value stays in the history of the repository, so the password must be changed on the camera.

### Fixed

- **The position of a 6-axis arm is the one of its 3D model** (the sign of Y was mirrored), and a point is solved with the same rule as HYDRA-UMC-STUDIO, starting from the posture the arm is in.
- **A jog sends where the tool ends up,** so the stored position follows the joints (a server that reads it is needed for that).
- **Importing a Work asks first when a solved point would swing a joint far from the one before.**
- **Adding a safety row that raises a limit asks for confirmation** like raising an existing one.
- A speed change and an acceleration change made close together are both sent; the second no longer replaces the first.
- The robot-by-robot stop sends every stop at once and the outputs after them, and it is no longer reported as a clean or saved stop: the server's global stop is not engaged by it.
- A STOP no longer waits for a slow session renewal, and an unreadable pinned certificate is reported as a server that cannot be reached.
- Only a success answer counts as a stop, a switched-off output or an accepted command.
- The certificate authorities are loaded once instead of for every request, which held the window.
- New credentials forget the session of the previous ones (token and role), also when a server that is already listed is added again with other credentials.
- A damaged settings file is no longer overwritten: it is kept aside, the last good copy is used and the program says so.
- Removing the last server empties the screens instead of leaving its data and a "connected" state.
- The label of the F-RAM erase box does nothing while the box is disabled.
- A saved work that arrives after the robot, the server or the chosen file changed is discarded.
- The trajectory screen names the work it holds, a work that cannot be loaded no longer leaves the previous one in the list, and Play says when the list was never sent to the robot. The help of the import button now says that it loads into the list.
- Going to a recorded point that turns a joint more than 30 degrees (`go_to_point_confirm_deg`) asks first and says how far and which robots move.
- Confirming a preview only acts on the robot the preview was shown for.
- Turning the latch of the global stop off asks first.
- A camera that is moving is told to stop even if its button disappears or the press is cancelled; the stop goes where the move went and is tried again if it fails, and a camera message no longer rebuilds the cards.
- The security panel is only refreshed when what it shows changed, so what is being typed is no longer put back with every reading.
- The per-model safety limits keep their field while it is typed in, instead of losing it after the first key.
- The administration screens are emptied when the server changes and drop the answers that arrive late, so one server's users, logs, security options or recovery codes are never shown as another's; the processor and temperature of the previous server are emptied too.
- A cut network link is noticed in about ten seconds instead of nearly a minute (`ws_ping_interval_s`, `ws_ping_timeout_s`).
- The age of each tool arm report keeps counting on screen, and an old report turns to unknown instead of staying "disarmed".
- The Server Admin screen no longer says "Saved" when the server answered without saving an option; it names the option.
- A firmware flash uses the options, board and robot that were confirmed, cannot be started twice or while a robot is running, and a board change asks for its own file.
- The Linux package script works when it is called from the root of the repository.
- A server with a pinned certificate is found over HTTPS and shows its camera pictures, and HTTPS can be chosen when a server is added by hand.
- The heated bed, vacuum table, Pick & Place and kinematic brain screens say that they only store settings; switching a module off leaves no output on, and stepping the tool changer no longer marks it as referenced.
- One message from the server that cannot be handled no longer ends the reception while the screen still says "connected".
- A missing or unreadable joint reading is shown as "?" and the robot is not moved until all six are known.
- Closing waits for a STOP on its way, asks first while robots are playing, and signs out on the server (also when a server is removed or its account changes).
- The live state of the twin no longer stays frozen when the twin starts again.
- The program no longer ends at start on a computer that also has PyQt5 installed.
- A reservation made by this program is renewed on every screen, and putting a robot in safe mode no longer waits for a reservation on its way.
- Every security warning of the server is shown, not just one.
- An untouched audit line with very small numbers is no longer reported as changed.
- A damaged telemetry point or robot group number no longer stops a screen, and the log kept while the program is open is bounded (`log_max_entries`, 5000 by default).
- A tool changer file with wrong types is refused, and a file that cannot be read or written says so.
- Removing a server, an uploaded app or a module, resetting a module and changing the port of the server ask first; the password typed to remove an app is cleared.
- The account chosen to be changed stays chosen when the list is read again, and cancelling the warning of the data reception no longer loses the pending changes.
- The connection state in the header, a few messages and labels that were in English only are translated, and a button that showed its key says Save.
- If the interface cannot be loaded, a window says so and the reason is written to `hydra_suite_error.log` instead of the program closing without a word.
- The local build scripts remove only their own output from `dist`, use the same PyInstaller version as the release build, and the `.spec` file includes the images.
- The Windows installer also speaks Portuguese and Japanese, and a passing build no longer closes the failure notice of another one.
- The main menu works with the keyboard and screen readers, and each server state has its own sign besides the colour.
- The telemetry on screen can be saved as CSV, and the audit filter knows the types the server writes today.
- Texts no longer speak of a browser, and in Chinese the stop of the droids no longer reads as the stop of the robot arms.
- Documentation matches the program again (window size, mesh source default, languages, bench plan of the tester).
- Loading a work whose wrist angles do not fit the model says which points would turn the tool another way and asks first.

### Changed

- The check of the path before Play and Send is on by default; its switch still turns it off and a saved choice is kept. The README says first that the app has never been used with a real controller or robot.
- **Check imported Works and recorded points of 6-axis arms made before this version:** their Y now means the side the 3D model shows. Try them at low speed with the robot clear.
- The safety checks now press F12 with a real key, require the XY table reset to send its command, check which way the base of every arm turns and that the F-RAM is only erased when ticked.

### Added

- The robot screen moves in steps like HYDRA-UMC STUDIO: XYZ and base buttons with the shared step size, home pose and reset (both ask first). A step the arm cannot reach, above the limit of the model or swinging a joint more than 20 degrees is not sent.
- The application menu saves a copy of the settings (the choices of this program and the settings of the server, without passwords or tokens) and loads the choices of this program back. The first-steps list marks the copy as done.

## [0.8.1.6] - Safer STOP, playback and jog, and release of the global stop

### Fixed

- A STOP drops the moves still waiting to leave, and a move keeps the number it had when it was asked, so it can not move a robot after the STOP.
- The STOP of one robot has the short deadline and one retry of the global one, stays enabled, and the robot is shown stopped only when the server answers; Play waits until then.
- A joint slider moves a limited step per order (`sliderJogMaxStepDeg`, 20 degrees), only with a live connection, and a drag is no longer cut at its first step.
- Play, Continue, "go to point" and the first slider move ask first when combined robots will move too, naming all of them; the hint of the combined switch says what it really does.
- A second press of Pause, or of a module toggle, within `repeatGuardMs` (1000 ms) is ignored.
- Recorded points and the selection belong to one server, controller and robot: they are not carried to another machine.
- A setting changed while the robot moves is no longer lost when a partial update arrives.
- A camera stream refused with an expired session renews it instead of failing with a program error.
- The settings are saved by an installed copy too (the folder is created), and a failed save is written to the log.

### Added

- An administrator can release the global stop from the header, and its refusal has its own message.

- Robot Control: the playback card is as tall as its contents (the acceleration slider was drawn across the accessories card) and the panel scrolls when it does not fit in the window.
- XY Table: the jog card is as tall as its contents, so its buttons stay inside it. The Qt Quick check fails when a control of these two panels leaves its card.

- READMEs: the safety note says which real machines motion commands have moved (a 3D printer and a pick and place machine, not a CNC or a laser).

### Changed

- The SDK is pinned to its release 0.8.0.2: every reference to HYDRA-UMC-SDK in this repository names the tag v0.8.0.2.
- The copy of the document policy takes the canonical text of the SDK: a `package.json` that does not hold what is expected is refused with a message instead of raising.
- The lock of the shared tools records the current text of the shared files.
- The README screenshots are taken again with the current interface.
- The screenshots of the README are taken again from the current interface, with made-up data.
- The lock of the shared tools records the current text of `tools/status_lights.py` and `tools/universal_readme_check.py`.
- The name and e-mail of the author are now in the file headers.

## [0.8.1.5] - Hydri the assistant, motion presets and tooltips in the window

- **Hydri, the assistant of STUDIO, is in the Suite:** a small mascot over the work area says what the screen shown is for, walks through a task step by step and answers a question typed in any of the eight languages, on this computer only, with no language model, no microphone and no server route of its own. "What is missing?" and "what is wrong?" are answered from the reads the first-run checklist already makes. It can read aloud (off by default, with three speeds), can be dragged, moved with the arrow keys or pinned, and can be turned off, resized, stilled or set to open by itself in Configuration, Preferences. It gives no orders: it only opens screens and the Help, and STOP stays above everything. Where STUDIO does a task the Suite does not (adding controllers, setting up robots, gamepads), it says so. The Help has a guide about it. Its checks are in `tests/assistant_checks.py` (run by `tests/verify_help_levels.py`) and in `verify_qt_suite_shell.py`.

- **The controls of the window explain themselves:** the buttons, fields, boxes, lists, sliders and clickable surfaces of the window that had no help show a tooltip that says what each one does, in the eight languages. `tests/control_tips_checks.py` (run by `tests/verify_client_messages_translated.py`) fails when a control has no tooltip or a language is missing a text.

- **The README counts 83 offline verify scripts:** the verifier of the motion presets is included, in the eight languages.

- **Tooltips on the tool changer, XY table and firmware screens:** their selectors, fields and buttons say in a few words what they do when the pointer rests on them, in the eight languages. A test keeps the screens and the language files in step.

- **Moves with presets (motion request of version 2.0), off by default:** Configuration, Preferences has the option of this program and the preset (slow, medium or fast). With it on, and only when the server announces the capability, the joint sliders, plain jogs and the reset of the arm go out as `POST /api/robot/{id}/motion`; the server clips them to the limits of the machine. Jogs that move an axis and carry joints solved by the program, the XY table and STOP are sent as before. The texts are in the eight languages. Evidence: simulator.

## [0.8.1.4] - Flash and operator PIN switches, versions and maintenance in Updates, and tooltips in Connected apps

- **The flash switch always asks for the password and a one-time code:** turning on the flash with a signed update manifest now asks for both every time, whatever the update switches of the server say, because the server refuses the change without them.
- **The Updates screen can order the display to forget its operator PIN:** under the flash switch it has the switch of the server for it (`operatorPin` of `GET/PUT /api/admin/server-config`, off by default, locked when the environment of the server fixes it; turning it on asks a confirmation, the password and the code again, and sends `confirm: true`) and, once it is on, the button that gives the order (`POST /api/admin/operator-pin/reset`), the same as in STUDIO. The order always asks for the password and a six-digit one-time code (no recovery code), signs in again with them so the server sees a recent sign-in, and sends `confirm: true` and the code. The screen shows the order that waits for the display and the last result the display reported (it decides by itself whether to obey), says when the server has no key to sign the order, and tells each refusal apart (recent sign-in, second factor, wrong code, too many wrong codes, switch off, order already waiting, no key). Only an administrator sees it, and an older server shows nothing. The two routes are listed as unreleased in the route test until the pinned contract of the SDK has them. The texts are in the eight languages and `tests/operator_pin_checks.py` (run by `tests/verify_app_updates.py`) checks the answers, the refusals, the bodies of the routes and that the eight language files carry every text with the same placeholders (and the European Portuguese). Evidence: simulator; the test with a real display and a real Jetson is pending.
- **The Updates screen has the switch of the flash with a signed update manifest:** under the versions and maintenance section it shows whether the server accepts a firmware flash that carries the signed update manifest of its image (`updateManifest.flashEnabled` of `GET /api/admin/server-config`, off by default), where the value comes from (the saved configuration, the default or the environment of the server) and whether the server has a list of trusted keys. When the environment of the server fixes it the switch is locked. Turning it on asks a confirmation that says what it allows, asks for the password (and the code) again when the server wants a recent sign-in and sends `confirm: true`; turning it off asks for nothing. Only an administrator sees it, and an older server shows nothing. The texts are in the eight languages and the checks of the Updates screen verify that every language carries them (and the European Portuguese).
- **The Connected apps screen has a tooltip on its controls, in the eight languages:** the two counters (connected and administrators) and, on each connection, the role and the time it has been open say what they mean, the same as in STUDIO. A check keeps the language files and the screen in step (every tooltip has a control, exists in the eight languages, is translated and short).

- **The Updates screen has a section for the versions and the maintenance of the installed programs:** it reads `GET /api/admin/maintenance/status` and shows, for each program installed on the device, the release in use, the earlier release it keeps and the last event (installed, went back, install failed). With the same switch as the other update sections (off by default) it can install a package that is already in the packages folder of the server (optionally an older one, with its own tick), go back to the earlier release and clean up old releases, keeping from 2 to 50. Every action asks for a confirmation that names what it does, sends `confirm: true`, asks for the password and the one-time code again when the server wants a recent sign-in, and says in words why a run did not happen (routes off on the server, another run going on, installer failed or timed out, package not found, listen-only mode). The texts are in the eight languages and `tests/maintenance_checks.py` (run by `tests/verify_app_updates.py`) checks the answers, the refusals, the bodies of the routes and that the eight language files carry every text with the same placeholders (and the European Portuguese).

- **The app-update test no longer prints compared values on a failure:** `tests/verify_app_updates.py` reports only the label and a generic "values differ" message, so credential-derived data never reaches the log.
- **The SDK is pinned to its release 0.8.0.1:** every reference to HYDRA-UMC-SDK in this repository (dependency pins, workflow downloads and the lock file where there is one) names the tag v0.8.0.1.
- **The tests of the validator no longer depend on the reference of the run:** `build_repo` clears `GITHUB_REF`, `GITHUB_REF_TYPE` and `GITHUB_REF_NAME`, so the coverage workflow passes when it runs for a pushed tag as well as for a branch.

## [0.8.1.3] - Search of the installation documentation in the Help, host tests and a coverage floor

- **The shared project tool and validator are refreshed:** `doctor` counts a CHANGELOG note written right under the version heading, and the ecosystem release check reports a clear problem when `repositories` is not a list.
- **The README is regenerated from its source:** the iOS app is listed as SwiftUI in the related repositories, in the eight languages.

- **Host tests for the tools and for the parts of the app that had none:** one test file for each of `lessons_lint`, `workflow_hygiene`, `hydra_project_tool`, `status_lights`, `ci_validate`, `universal_readme_check`, `make_structure`, `make_architecture`, `_readme_svg`, `_doc_policy` and `build_test` (small repositories written in a temporary folder, child processes and the network replaced by doubles), plus `net/discovery.py` (a mock HTTP transport and a fake multicast browser) and `render/viewport.py` (OpenGL as a recording stand-in), none of which needs a display, a graphics card or a network. The workflow `coverage-floor.yml` now runs them too, and the floor of `docs/coverage_threshold.json` is raised to 92.9 % of the lines and 89.3 % of the branches (the run measures 93.05 % and 89.45 %).

- **A floor for the test coverage of `hydra_suite/` and `tools/`:** the workflow `coverage-floor.yml` runs the verifiers (each in its own process, followed by coverage through `.coveragerc`), the profile-path tests and the route check under coverage and fails when the lines or the branches fall below the floor in `docs/coverage_threshold.json` (67 % of the lines and 60 % of the branches as measured, the verifiers leave most of the tools of the repository unreached); `tools/hold_coverage_floor.py` makes that comparison.

- **The checks of the Help panel and the count of verifier scripts follow the search of the documentation:** `tests/verify_qml_panels.py` expects the new Search the documentation button in the Help (the only button when reading aloud is off, off until something is typed, first of three when it is on), and the README and its seven translations say 82 offline verify/smoke scripts, the number `tests/verify_readme_facts.py` counts.

- **The Help can search the documentation of the installation, as Studio does:** a new button, Search the documentation, sends what is typed in the search box to the server (`GET /api/docs/search`, which asks the documentation service) and shows above the chapters the sections that match, each with the sentence that answers it, the document it comes from and its citation, and whether the documentation is signed. It only reads: nothing is generated and no machine is moved. It says so when no server is chosen, when the server has no documentation service (or is an older one), when the session may not use it, when the question is refused, when the service answers something that cannot be read and when the connection fails. In the eight languages, with the words of Studio. `panel_logic/docs_search.py` holds the logic and `tests/verify_docs_search.py` checks it; the route is listed as not yet in the pinned release of the shared contracts until the pin moves.

## [0.8.1.2] - Update from a signed file, current ecosystem map and fixes

- **The shared tool lock no longer names the removed workflow:** `tools/shared_tools.lock.json` drops `dashboard-dispatch.yml`, which is not part of the repository any more.

- **No workflow runs on a timer any more:** the scheduled triggers (and the notice sent to the central dashboard, where there was one) are removed, so GitHub Actions only works on the software of this repository when it changes or when a person starts it.

- **The packaging spec no longer names a folder of one computer:** `HYDRA-UMC_SUITE.spec` took the Qt plugin folders from a fixed path into a user profile; it now finds them in the PySide6 the build runs with. `tools/extra_checks.py` also fails when a versioned text file holds a path into a user profile (`C:/Users/<name>/...`, with backslashes or seen from WSL), tested in `tests/test_profile_paths.py`.

- **Updates has a section for the Android apps:** as in Studio, it shows the version of the phone app and of the watch app the server holds, uploads a newer signed APK (or takes an uploaded one away) with the same proof of a recent sign-in as any other update, and says why the server refused a file. It needs a server with `appUpdates.enabled` in its configuration. The update from a file shows the apps a bundle carries as rows of their own.

- **The evidence of the Map of the ecosystem is the current one:** `assets/maturity_ledger.json` is again the copy of the ledger of the documentation hub.
- **The SDK is pinned to its release 0.8.0.0:** every reference to HYDRA-UMC-SDK in this repository (dependency and workflows) names that tag.

- **The device can be updated from a signed file, in Updates:** the new part *Update from a file* sends a package file chosen on this computer, shows what the device would change (each program, from which version to which, and its notes) and installs it only after the confirmation, with the one-time code of the device and, for an older version, the password again. Installing uses the same switch as the other updates (off by default); the server must have the upload switched on. Eight languages. Tested against a simulated server only.

- **The check of the routes runs against the current release of the SDK** (0.7.9; it was still on 0.7.5).

- The help of the switch that makes a global stop hold the robots says that the server now ships it on (eight languages).
- **The Help can be read aloud:** a new choice in the Preferences, *Read the Help aloud* (off by default), adds Read aloud and Stop reading buttons to the Help, with a reading speed of slow, normal or fast. It uses the speech of the computer, as the voice of the assistant of Studio does: nothing is downloaded, no microphone is used and nothing is sent to a server; long texts are read in pieces at the ends of sentences, and a computer with no voice for the language simply does not read. In the eight languages, with new checks. Nothing here changes the machine.

- **The Help has a chapter for every screen, in four levels:** besides the step-by-step guides, each of the 46 screens now has its own chapter with a basic level (what the screen is for), a medium one (how to use it), an advanced one (its limits and what to do when it fails) and a technical one (the routes of the server it uses, who may use it and how often it asks again, written only from routes the program really calls). The Help opens at the chapter of the screen it was asked from, with a choice between that screen and every screen, from the new entry *Help for this screen* of the application menu or from the Help tab of the configuration; the search covers chapters and guides, the level is kept as before (a new *Medium* level, and the guides are spread over the four levels), and the guides name the screens by the menu in use. In the eight languages, with new checks that every screen has its chapter and every technical route exists. Nothing here changes the machine.

## [0.8.1.1] - Password and one-time code before updating, grouped menu, password eyes and motion request limits

- **Updating the device asks for the password and a one-time code again, and the switches of the server are in Updates:** the confirmation of the update of the HYDRA-UMC programs and of the programs installed on the device now shows the password (with an eye) and the one-time code of the account when the server asks for them (on by default), signs in again with a request of its own before it starts the update (the session of the program is not touched) and keeps the question open when the password or the code is wrong. A refusal of the server (a recent sign-in, a code, or an account without the second factor) shows the fields or says what to turn on. A new card holds the switches of the server: look for newer releases and allow applying (both off by default; allowing applying asks a confirmation), ask for the password and ask for a one-time code (both on by default; turning one down asks a confirmation) and the seconds a sign-in counts as recent. The table of installed programs says whether signed release tags are required, and a program whose release tag is expected not to verify shows a warning before the update. Texts in the eight languages; checks in `tests/verify_ecosystem_health.py`.
- **The motion request of version 2.0 has a section in Safety limits, off by default:** the administrator turns it on (with the confirmation that already asks before a protection is lowered), chooses the highest preset allowed (slow until raised), the default preset, the types the machine takes (joint, jog, home and stop ramp) and the ceiling of the speed of the tool of each preset (at most 250 mm/s, a faster preset never lower than a slower one). Only what changed is sent to `PUT /api/admin/safety-limits`; the server clips every request and refuses a value it does not understand. Eight languages. The SUITE does not send version 2.0 requests yet; nothing here has moved a real robot.
- **Every password field of the window has an eye:** the credentials, camera, users, second-factor and signing-key fields can show what was typed and hide it again (hidden by default, label in the eight languages, shared button). A check of the setup-screens verifier and a new check (tools/check_password_eye.py, run by its own workflow) fail when a hidden field without an eye is added.
- **The side menu is one list in groups that fold:** every screen is now reached from one list on the left in six groups (Operate, Work, Equipment, Boards and firmware, Ecosystem, Administration), without entering and leaving submenus, with the title "Group / Screen" above the screen. The configuration is one entry whose tabs are in four groups (Mine, People and notices, My cell, System) shown above the screen. A heading folds its group and the choice is kept in the configuration file of this program only; until one is made every group is open when the whole menu fits and, if not, only Operate and the group of the screen shown. An account that is not an administrator is not offered the administration screens. The earlier root menu with its submenus stays for two versions as the *Classic menu* choice of the Preferences (off by default, as in Studio), and the guides of the Help name the screens by the menu in use. In the eight languages, with new checks. Nothing here changes the machine.

- **One list of the screens, in groups:** the navigation now has a single list of every screen in six groups (Operate, Work, Equipment, Boards and firmware, Ecosystem, Administration), with the configuration as one entry whose tabs are in four groups (Mine, People and notices, My cell, System): the same groups as the side menu of Studio, compared with it by a check. The menu on screen is still the earlier one in this change; the program already hands the menu the groups, the entries an account that is not an administrator is offered, the title "Group / Screen" and the groups that are folded, kept in the configuration file only. In the eight languages, with a new headless check. Nothing here changes the machine.

- **Next steps in the installation screen:** the first-run checklist of the Setup menu now lists seven steps (the server answers, a controller, a robot, two-step sign-in, a camera assigned to a robot, the phone and a copy of the settings), says what asks for attention (the server does not answer, robots without a connection) and lets the next step be put off for a day or marked as not applicable, kept in this program's own configuration file only. What the server does not report yet (the phone and the copy of the settings) is shown as not known and counted neither as done nor as pending. The same rules as the next steps of Studio. In the eight languages, with a new headless check. Nothing here changes the machine.

- **The update of everything installed works with the root helper of the device:** the confirmation asks for its six-digit one-time code while the device says it needs one and sends the identifier of the look, a program that keeps an earlier version has a Go back button, and the reasons and failures of the signed packages have their sentences in the eight languages. Tests added.

## [0.8.1.0] - STOP button always reachable

- **The STOP button can be pressed with any window open:** a modal dialog took the presses outside itself, so a first press on the STOP of the header only closed it or did nothing, and a file, colour or message dialog of the system blocked the whole program. The STOP is now drawn above every window, dialog and menu, the file and colour pickers are now the program's own, drawn inside the main window instead of the ones of the system, and the question before deleting a recording is the one of the program. The STOP verifier opens each of them at two sizes and fails when a press does not arrive.

- **Server security has the switch of the global stop retry of the orchestrator:** whether the orchestrator keeps asking the server to confirm a global stop, as in HYDRA-UMC-STUDIO. On by default, switching it off asks first, and it can only be changed when the server knows the configuration file of the orchestrator. In the eight languages.

- **The screenshots of the README can be taken on a GitHub runner:** the manual workflow `screenshots.yml` (started by hand only, read-only token, no secrets) runs `tools/capture_screenshots.py` on the offscreen Qt platform and keeps the pictures as an artifact; `docs/SCREENSHOTS.md` says how to start it and use them.

## [0.8.0.9] - Global stop switch, format 2 flasher, newer release notice and safer confirmations

- **The Security panel can switch on the signed release of the global stop:** a switch (off by default) and a write-only key field next to the other stop options; the field is emptied as soon as the key is sent and the key is never shown again. A server whose key file is named in its environment or security file shows it as fixed.
- **The flasher works with format 2:** it reads `<image>.hdr2` and `<image>.sig2` from the release, checks the signature over that header and the image before anything is sent, and passes both to the server; a release without `firmware_manifest.json` lists its application images from those records. The check of the old format is gone: no board accepts it.
- **Watch notice of the phones:** the server security page shows, read only, which phones say they tell their watch about a newer release of the app (hidden on a server without that route).
- **SUITE tells you when a newer release of itself exists:** a bar at the bottom of the window names the version and links to the releases page; it can be hidden for that version, and the Updates screen has the switch (on by default). At start the program reads its own published version on GitHub; it never installs anything. Eight languages.
- **The Security panel has the switch that requires the Ed25519 signature of a flash:** `production.requireAsymmetricSignature` (off by default, locked when its environment variable fixes it) is read from the server and saved on its own, with its text in the eight languages. The SDK is pinned to its newest release.
- **A slow answer no longer replaces a newer one in Submitted models:** a read of the list that was still waiting (for a server that did not answer, for example) could arrive after a newer read and overwrite its result with "The server did not answer", or mark the panel as idle while the newer one was running. Only the newest read counts now.
- **Sim covers the robots combined with the one pressed, and says it belongs to this program:** the check before a command leaves works out the robots it reaches the way the server does (the target and the robots combined with it, except for a trajectory, a table move, enable and disable), setting the joints counts as a real command, and resuming a paused playback of a robot in Sim is refused. The hint of the Sim mode (eight languages) says that another program, the STUDIO or a phone can still move the robot.
- **The safety limits send only what was changed and ask before lowering a protection:** a save no longer rewrites the jog arming, the reservation rule or the limits by model that were not touched, says when nothing changed, and asks for a confirmation (eight languages) when the jog no longer has to be armed, a reservation no longer names its controller, the arming lasts longer, a limit is raised or removed or the audit is taken less often.
- **Switching TLS off or the restriction to trusted networks off asks first:** both show a confirmation (eight languages) before they are sent; switching them on does not ask.
- **A firmware image is refused when the installed version cannot be read, unless the downgrade choice is ticked:** the flash used to go through without any comparison; now the preflight says so (eight languages) and, when the choice is ticked, the log records that the version was not compared.
- **Five comments describe what the code does now, not what it used to do:** in the relay of connection errors, the operator's local settings edit, the delta of the WebSocket state, the edits of one robot and the scheduler. Comments only: no behaviour changes.
## [0.8.0.8]

- **The SDK is pinned to its newest release:** the continuous integration now fetches the contracts of that release, which already holds the routes the REST route check used to treat as not yet released.
- **The job dispatcher options offer the choice for a robot the server has not heard from:** the Security tab of the Server admin screen shows the selector (do not acknowledge its stop, or acknowledge it from the state of this server), sends it with the other dispatcher options, shows when the environment fixes it, and warns after saving that the acknowledgement applies from the next start of the server. Available in the eight languages.
- **Two-step sign-in offers new recovery codes:** when two or fewer recovery codes are left the Server admin screen suggests generating new ones, and a button asks the server for them (it asks for the password and a current or unused recovery code; the old codes stop working). Available in the eight languages.
- **A server error on the global STOP no longer ends the attempt:** when `POST /api/stop-all` answers with a 5xx status the SUITE stops the known robots one by one, as it already did for a rate limit or a missing route, and the banner starts with "STOP sent, no reply yet" (eight languages) until an answer arrives. A test covers it.
- **The robot-by-robot STOP also switches the valves and pumps off:** like STUDIO, it sends a switch-off (with one retry) for every valve or pump the local mirror shows on, and a robot whose output is not confirmed off is listed as needing attention and the result is not shown as clean. A test covers it.
- **The SUITE tells when the server is stopped only because it restarted while stopped:** when the server comes back with the global stop still on, an amber notice next to the stop badge says that an administrator must release it (in all eight languages). The Security panel gets the new switch "While the global stop is on, refuse every command that moves a robot" (off by default; stop and disable still work), and the two limits of the global stop are gone because the global stop is never rate limited now.

- **PAUSE is sent without `If-Match`, like STOP:** a playing robot changes pose at every step, so a pause carrying the revision of the play was refused with a 412 almost every time.
- **Text from the server is drawn as plain text in the administration log, the audit record and the lists of accounts and robots:** a name or a reason written by another client can no longer change how a line looks or load a remote image. `tests/verify_conditional_audit.py` checks it.

- Build version synchronized with `hydra-umc.project.json` and the repository-native version source.

## [0.8.0.7]

- **Simulation bench: a cut answer and a server that is off, comes up, drops the connection and comes back:** `tests/verify_session_and_errors.py` now checks that a settings answer cut in the middle of its body fails the read with a network error and the next read works, and that the reconnect loop of the connection keeps trying while the server is off, connects when it comes up, comes back by itself after the server drops the connection, keeps the session without a new login, ignores text that is not JSON and a message that is not an object, and shows the state of the connection that survives. `docs/SIMULATION.md` lists every scenario of the bench and the physical tests that are still pending, and the evidence of the manifest is now `simulator`.

- **The Updates screen keeps its table and asks again when the first look after an update fails:** once a job ended, the table was read a single time, and a server that had just restarted (or any failed look) left the screen without programs for good; now the table that was on screen stays, the look is repeated at the interval of the follower until it is answered, and after the limit of silence the screen says so and offers Look again. The verifier forces that order (the job says done at once and the first four looks fail).

- **The verifiers that talk to a simulated server run on a loop that stays current to the end of every run:** qasync stops its loop before the last pass over the pending events, so a request that was stepped in that pass found no event loop and the check failed on some runs only (the updates screen after a restart was the one that showed it). `tests/steady_qasync_loop.py` keeps the loop current in that pass, the eight verifiers with a simulated server use it, and a check forces a step into that moment.

- **The signature check of firmware and the pinning of certificates notify the signal of settings and security, and the verifier of the bridge lists the properties that keep the general signal:** a change in either of those two forms re-evaluates only the properties of settings and security, not the other screens; the verifier fails when a new property is put on the general signal without being listed with its reason.

- **The 44 new common words of the shared texts are in the eight language files:** `COMMON_STOP`, `COMMON_START`, `COMMON_SETTINGS`, `COMMON_SIGN_OUT` and the rest of the 100 words of `contracts/i18n/common.json` of the SDK, written by `tools/i18n_common.py render lng`; the language-file test expects 100 common words.
- **Server Admin shows and changes the switch that makes the safety zones service read the droid emergency stop (`hydra_suite/panel_logic/droid_estop.py`, `GET` and `POST /api/droid-estop/settings`):** off by default; the section is only for an administrator, a change in either direction asks for a confirmation on screen and sends `confirm: true` (the server asks for it again and records the change), it says whether the link to the droid bridge is up, and it stays out of the way on a server without the service or with one that has no state file for the setting. The sentences are in the eight languages (`DROIDESTOP_*`). The reading, the body, the confirmation, the refusals and the sentences are checked in `tests/verify_hil_bridge.py`; the route needs the server and the contract that declare it.

- **The SROS2 section of Server Admin reads and changes the real requirement of the ROS 2 bridge when the server can reach it (`GET` and `POST /api/ros2-bridge/settings`):** it shows the value in the configuration file of the bridge apart from the value the running bridge started with, says when the two differ and that a change applies when the bridge restarts, warns when the ROS 2 security variables of the bridge are not all set (with the requirement on it would refuse to start) and does not offer a change the bridge was started without allowing. A change, in either direction, is confirmed on screen and again by the server, and the reason of a refusal is shown. When the server has no route, no bridge configured or the bridge does not answer, the section says which and falls back to the lines to add to the file of the bridge by hand. All the sentences are in the eight languages and `tests/verify_hil_bridge.py` covers the reading, the body, the confirmations and the sentences.


- **The SDK pin and the shared tools are up to date:** the SDK dependency names the newest release tag, and the shared tools are the canonical copies again.
- **The status of the developer server is read from `GET /api/dev-server/status`:** the client and the list of routes of the tests follow the route that the SDK declares and the server registers; the server still serves the old `developer-node` route as an alias.

- **Server Admin has a section for the SROS2 requirement of the ROS 2 bridge, off by default and honest about what it can do:** the bridge keeps `security.require_sros2` in its own configuration file and does not report it to the server, so the section says plainly that SUITE can neither read nor change it and never says the bridge is secured. Switching it on only shows the section to add to the file of the bridge and the three environment variables the bridge checks at start (`ROS_SECURITY_ENABLE`, `ROS_SECURITY_STRATEGY`, `ROS_SECURITY_KEYSTORE`); nothing is sent to the server. All the sentences are in the eight languages and `tests/verify_hil_bridge.py` covers the lines. Reading and changing it from here needs a route that the bridge and the server do not offer yet.

- **The Updates screen also updates every program installed on the machine (applying is off by default), as in STUDIO:** under the section "HYDRA-UMC updates" a part lists the services of the device and the server with its Studio against the newest release of each (`GET /api/admin/fleet-update`, administrators only), with the installed and the newest version, what would happen to each, the reason when it is left alone, and, for the one being updated, its step, the time it has taken and the free disk. "Look at the device" (`POST /api/admin/fleet-update/plan`) changes nothing. An action, a state, a step or a state of the run that this program does not know is shown as not known, never as done or up to date, and a program that way is not offered. It uses the same switch as the section above ("Allow applying updates from this program", off by default, kept in the configuration file of the program) and the server must allow it too: until both say yes it only looks. With both on, "Update what can be updated" (`POST /api/admin/fleet-update/apply`) and "Resume" for a program that was cut, failed or was put back (`POST /api/admin/fleet-update/resume`) each ask first, naming every program with the version it has and the one it will get, and saying that the server is updated last and restarts; the device keeps a copy of each program, updates them one after the other, stops at the first failure and puts the earlier program back when it does not hold, which the screen says with the reason in words, including a unit that was not restored. The server restarts at the end of its own update, so the screen keeps asking while the answers fail (a refused connection or a 502 is a reason to wait, never a failure), says it is waiting and for how long, ends with the result as soon as the file stops saying it is running and, after five minutes of silence, says so and offers to look again instead of staying stuck. A run the server reports as cut is told as cut. Listen-only mode refuses the look, the update and the taking up before they leave the program. A Help guide explains the steps and all the sentences are in the eight languages (`language/*.lng`, with the common words taken from the shared contract). `verify_ecosystem_health.py` checks the reading, the buttons, the confirmation, the follower and the screen against a simulated server, including the connection cut, the 502, a long silence, a run that was going on when the screen was opened, each way the request can fail and listen-only mode; the real update on a machine is not proved yet.

- **The Updates screen has a section "HYDRA-UMC updates" (applying is off by default), as in STUDIO:** it sets the server, Studio and the agent of the operating system against the newest signed release of each (the server looks them up, `GET /api/admin/self-update`, administrators only) and shows the installed, the earlier and the newest version with a state; a state this program does not know is shown as not known, never as up to date. Until "Allow applying updates from this program" is turned on (kept in the configuration file of the program, off by default) it only looks; with it on, and the server allowing it, Update and Go back are offered, each after a confirmation that names the program and the two versions, and an update needs a program that is behind with a signed package while going back needs an earlier release. The job shows its steps (checking, downloading, verifying signature and hash, applying, restarting the program, done) and the reason when it fails, such as a signature that did not hold, a cut download or a release that did not pass its health check and was put back. The server restarts in the middle of its own update, so the screen keeps asking while the answers fail (a refused connection or a 502 is a reason to wait, never a failure), says it is waiting and for how long, ends with the result as soon as the server answers again, and after four minutes of silence says so and offers to look again instead of staying stuck. Listen-only mode refuses it before it leaves the program. A Help guide explains the steps. All the sentences are in the eight languages (`language/*.lng`). `verify_ecosystem_health.py` checks the reading, the buttons, the confirmation, the follower and the screen against a simulated server, including the connection cut, the 502, a long silence and each way the start can fail; the real update on a machine is not proved yet.

- **The SDK contracts of the route check are pinned to `v0.6.4`:** the workflow fetches the tag of the SDK instead of a commit; the common texts (56 words in the eight languages) already equal the contract.

- **Four more verifiers and a simulation bench with a coverage report:** `tests/verify_catalogs_and_tool_tables.py` (the robot catalog, the tool list and its categories, the panel grids, the status words in the eight languages), `tests/verify_service_badges_and_log_handler.py` (the colour and the word of a service for every combination of what systemd and the health check say, in the eight languages, and the handler of the Logs panel), `tests/verify_update_check_and_signature_vectors.py` (versions, the manifest reader, the settings file, the fetcher that opens only https, the whole check against a failing or lying fetcher, and the signature check against the published test vectors of the algorithm and 80 damaged signatures). The new workflow "Simulation bench" runs the verifiers that talk to a fake server on their own and a second job runs every verifier under coverage and prints the result.

- **Guided tours, off until they are turned on:** the Preferences have a new choice, "Offer the guided tours" (no by default, kept in the configuration file of the program). When it is on, the application menu offers the **Guided tour** (five cards: the menu, the ecosystem health, Server Admin, the stop button and where to start it again) and the Ecosystem health screen offers the **Tour of this screen** (the services and the controller boards). A card has its step number, Back, Next (Finish on the last), Close and "Do not offer tours again"; the arrow keys move through the steps and Esc closes the tour. Turning the preference off closes a tour that is open. Unlike the tours of STUDIO a card does not light up a part of the window: it is a card in the middle that says where to look. All the sentences are in the eight languages (`language/*.lng`); `verify_preferences.py` checks the preference, the cards, their numbering and their sentences.

- **The language files carry the common words of the apps, and 49 sentences that said the same thing now use them:** the 56 words that every app shows the same way (`contracts/i18n/common.json` of HYDRA-UMC-SDK: confirm, cancel, save, close, delete, pause, name, password, robot, temperature and the rest) are in the eight `language/*.lng` files as `COMMON_<ID>`, written for them by `tools/i18n_common.py render lng` of the SDK and checked by `check-suite`. 49 keys that held one of those words with exactly the same text in the eight languages (the save and cancel buttons of several panels, the columns of time, type, robot and account, the three roles, the approve button and others) are removed and the screens ask for the common one; nothing changes on screen. The keys whose name is built at run time were left as they are. `verify_language_files.py` checks that the 56 words are in the eight files, that they are the ones of the contract when the SDK is at hand, and that the removed keys do not come back.

- **The Ecosystem health screen shows the last health frame of each controller board, and Server Admin has the switch (off by default), as in STUDIO:** under the services, a "Controller boards" panel lists the eight slots as the brain heard them (the age of the last frame, its sequence, the CAN error counters, the stalls, the uptime and the flags by name), with plain sentences for a slot never heard, a brain that does not answer and a slot with no reading. Nothing is invented. The panel is not on the screen when the server does not offer the route (`GET /api/ecosystem/node-health`, read only, an administrator has to turn the option on in Server Admin, which shows where the setting comes from and locks it when the environment sets it) or the account may not read it. The sentences are in the eight languages (`language/*.lng`). Tests of the reading, each way the route fails, when the panel is hidden, the sentences and the switch.

- **Server Admin has the two switches of the executor of the assigned jobs (as in STUDIO):** the job dispatcher section shows "Run the jobs the job dispatcher assigns to the robots of this server" (off) and "Really move the robots" (off: a dry run that only writes in the log what it would start), each with where it comes from (default, file or environment; a switch set by the environment is locked), the note that it applies at the next start of the server, a warning after saving, and a confirmation with its own words before the robots may move by themselves. Only the switches that are not locked are sent, and a server that predates the executor shows nothing. The sentences are in the eight languages (`language/*.lng`). Tests of the reading, the view, the request, the confirmation, the warnings and the sentences.

- **The camera cards have a signal of their own (twelfth step of splitting the change signal of the Qt Quick bridge):** the 2 properties of the camera cards (the list of cards and the robot options) notify `cameraCardsChanged`; every state tick of the server and the methods that only change what the cards show (the edits of a card, the discovery of USB devices and of stream paths, the move of the camera) announce only that signal, so a poll of another screen no longer rebuilds the cards while one is being edited; a general change still reaches the cards, and the frames of the cameras keep their own signal. `tests/verify_bridge_signals.py` checks it.

- **The Works and the recorded trajectory of the selected robot are covered by the signal checker (eleventh step of splitting the change signal of the Qt Quick bridge):** the list of Works files and the rows of the recorded trajectory announce a signal of their own, and recording or deleting a point announces only that one (a notice, and the move of the robot to a recorded point, keep the general change, because they change what other screens show); `tests/verify_bridge_signals.py` now checks the properties and that deleting or recording a point reaches the trajectory and not the other screens.
- **The live lines of a flash and the frames of the bus monitor announce only their own screen (tenth step of splitting the change signal of the Qt Quick bridge):** the progress of a flash cycle (every line the bootloader client reports, and the start and the end of the cycle) announces `flasherChanged` and every frame of the bus monitor of the Tester announces `testerChanged`, instead of the general `changed` that every other screen listens to; a general change still reaches both. `tests/verify_bridge_signals.py` checks that a progress line and the frames of the monitor reach only the Flasher and the Tester.

- **The handshake that reads a server certificate for pinning asks for TLS 1.2 or newer:** the connection that only fetches the certificate (nothing is trusted or sent) no longer leaves the minimum protocol version to the default, as the connection that checks a pin already did; the test server of the pin check asks for it too.

- **The server list, the setup screens and the switches of the Server Admin screen have a signal of their own (ninth step of splitting the change signal of the Qt Quick bridge):** the 6 properties of the server list and the setup screens notify `serversChanged` and the 9 of the switches and read-only states of the Server Admin screen (hub gate, plan identity, model reports, Live Activity, twin feed, URTC arms, HIL bridge, watchdog proposals, access options, developer nodes) notify `adminSwitchesChanged`; the 5 and 13 methods that only change what those screens show announce their own signal, and the rest still announce `changed`, which forwards to both. The checker `tests/verify_bridge_signals.py` covers the new groups.

- **The server logs screen and the robots catalog have a signal of their own (eighth step of splitting the change signal of the Qt Quick bridge):** the 5 properties of the logs and the 9 of the catalog and the submitted models notify `adminLogsChanged` and `catalogChanged`; the 5 methods of each that only change what those screens show announce only their own signal, and the one that does not write a field of the screen (the switch that enables a model) keeps the general one. A general change still reaches both groups. `tests/verify_bridge_signals.py` checks them.
- **The ecosystem screens have a signal of their own (seventh step of splitting the change signal of the Qt Quick bridge):** the 36 properties of the telemetry, the tier plan of the data lake, the services, the map and the AI family status notify `ecosystemChanged`; the 13 methods that only change what these screens show (the filters and the search of the map and of the services, the actions on a service, the plan of the tiers, the refreshes) announce only that signal, and the one that also changes what the health screen shows keeps the general one. A general change still reaches the group, and the telemetry chart listens to the new signal. `tests/verify_bridge_signals.py` checks it.

- **The settings and security screens have a signal of their own (sixth step of splitting the change signal of the Qt Quick bridge):** the 49 properties of the safety limits, the options of the Server Admin screen, the two-step sign-in, the user accounts, the server settings, the audit record, the identity of the server and the local and global settings notify `securityChanged`; the 17 methods that only change what these screens show (saving the limits, the filters of the audit record, the user accounts, the two-step sign-in, the identity of the server) announce only that signal, and the four that also change what other screens show keep the general one. A general change still reaches the group, and the safety form listens to the new signal. `tests/verify_bridge_signals.py` checks it.
- **The Kinematic Brain Stage and Overview screens have a signal of their own (fifth step of splitting the change signal of the Qt Quick bridge):** the properties of the two screens (19 and 9) notify a signal of their own, the handlers of their state changes and of the metrics of the Overview announce only that one, and a general change still reaches both. `tests/verify_bridge_signals.py` checks both. The robot picker of the Robot Control screen keeps the general signal on purpose: the robot chosen there is read by the reservations, the works, the trajectory and the 3D view.

- **The Module Config, ATC Tools and Tester screens have a signal of their own, and the pickers of the Flasher listen to the signal of the Flasher (fourth step of splitting the change signal of the Qt Quick bridge):** the properties of the three screens (19, 14 and 23) notify a signal of their own, the handler of each state change announces only that one (the Tester also announces the Flasher, because both show the flag of the CAN link), and a general change still reaches all of them. The robot and tier pickers of the Flasher, which the previous step left listening to the general signal, now listen to the signal of the Flasher, so they follow a change of the robot chosen by a state change of the server. `tests/verify_bridge_signals.py` checks the new groups.
- **A state change of the server reaches the Rack Manager, Pick and Place and XY Table screens without announcing a general change (third step of splitting the change signal of the Qt Quick bridge):** the properties of each screen (5, 8 and 10) notify a signal of their own, the handler of each state change announces only that one, and a general change still reaches all three. The robot pickers and the preview of the vacuum table of those screens listen to the signal of their screen. `tests/verify_bridge_signals.py` checks the three screens.

- **The reservations clock, the ecosystem health clock and the Flasher no longer announce a general change (second step of splitting the change signal of the Qt Quick bridge):** the properties of the Robot Control reservations (11), of the ecosystem health (7) and of the Flasher (29) notify a signal of their own; each one-second clock announces only its own, and every state change of the server that concerns only the Flasher reaches only the Flasher. A general change still reaches all of them, so nothing that announces one is left without an effect. `tests/verify_bridge_signals.py` checks the three groups.
- **The one-second clock of the connection lists no longer re-evaluates the whole interface (first step of splitting the single change signal of the Qt Quick bridge):** the properties of the admin clients and of the connection history now notify a signal of their own, the clock announces only that one, and a general change still reaches them. Before, each second the clock announced the general change that about 300 properties and several screens listen to (the 3D preview of the rack and the pick-and-place screen were rendered again each time). `tests/verify_bridge_signals.py` checks the signals; the other properties move to signals of their screen in the next steps.

- **The shared tools and the CI jobs have time limits:** the project tool, the validators and the build test pass a timeout to every child process (`HYDRA_UMC_GIT_TIMEOUT_S`, 120 s by default, and `HYDRA_UMC_COMMAND_TIMEOUT_S`, 3600 s by default; a value that is not a positive number means the default), and the baseline and notify jobs of the workflows carry `timeout-minutes`, so a stuck step ends with a message instead of holding a runner.
- **The certificate of a server can be pinned, per server, with a switch that is off by default:** a new card in the Settings screen (`tlsPinning` in the configuration file) reads the certificate a server shows with a bare handshake (nothing else is sent), lists its SHA-256 fingerprint, and keeps it under the address of the server; if the fingerprint read on the server is typed, the certificate is pinned only when it matches. With the switch on, a connection (REST and WebSocket) to a server with a pin trusts exactly that certificate and no other, whoever signed it, and a server without a pin keeps using the public certificate authorities; with the switch off nothing changes, so a server with a self-signed certificate is still refused until it is pinned and the switch is on. The new card is in the eight languages and `tests/verify_tls_pin.py` checks the switch, the pin and its removal against two real TLS servers with throw-away certificates.

- **The Security screen lists the flight policy switches of the machine bridges:** the UAV bridge's envelope requirement, human confirmation, chaining in flight and geofence upload, and the droid bridge's human confirmation and going home, with their labels in the eight languages (the same switches as STUDIO). The risky values ask for a confirmation first, as for the other bridge switches.
- **A server in read-only mode is told in the language of the program:** a request refused with `server-read-only` (423) is no longer shown as a robot in safe mode. The program says that the server is read-only and that only STOP and the safe-mode disable go through, in the eight languages (`MSG_ACCESS_SERVER_READ_ONLY`, `MSG_NET_REJ_READ_ONLY`). Checks in `tests/verify_access.py` and `tests/verify_bridge_access.py`.

- **Listen only can be set for one server (off by default):** next to the general switch, the access panel has a switch for the server of the selected robot (`listenOnlyServers` in the configuration, the list of `host:port`). While it is on, that server gets no command but STOP and the safe-mode disable and no write but the session and STOP (423, told to the operator in the language of the program); other servers are not affected, the switch is locked while the general one is on, and a damaged list leaves none. The text is in the eight languages. Checks in `tests/verify_access.py` and `tests/verify_access_network.py`.

- Build version synchronized with `hydra-umc.project.json` and the repository-native version source.

## [0.8.0.6] - Listen-only mode, one stop state in the header, the kinematic table of the SDK and the F-RAM self-test and erase in the Flasher

- **README: the platform statement:** a note says that where the README speaks of the CM5 it means the pilot bench that runs today, and that the target platform of HYDRA-UMC, an NVIDIA Jetson Orin NX 16 GB, is a design that has not been built or tested.

- **Listen-only mode (off by default):** a check box in the access panel makes the program show the robots and their data without sending any command. While it is on, every command is refused before it leaves (jog, speed, PLAY, PAUSE, tools, valves, pumps, trajectories, the enable of a robot and the rest) and the operator is told so in their language; only STOP and the safe-mode disable still go out, because refusing a stop would be the unsafe side. The choice is one for all servers and robots, is kept in the configuration and a damaged value leaves it off. Texts in the eight languages; 2 verifiers extended. The same mode also refuses every other write to the server (settings, services, cameras, users, files) before it leaves the program, with a 423, except STOP, the sign-in, the renewal and the end of the session (`access.listen_only_allows`, applied in the one request method and in the second-step calls of the connection; `verify_access` has 3 more checks).

- **Enabling the XY table writes its layout at once:** the table of a robot has the 300 mm layout from the first click, so the size fields and the jog answer without pressing Reset first, as in STUDIO. Comments that narrated old defects or pointed at STUDIO source lines were rewritten as plain descriptions.

- **The kinematic table is the document of the SDK, and the F-RAM routes are checked against the pinned contract:** `assets/kinematic_data.json` is now byte for byte `contracts/kinematics.json` of the SDK (`tests/verify_kinematic_data.py` compares both when the SDK is next to this repository or in `HYDRA_UMC_SDK_DIR` and reads its `schema_version`), the continuous integration is pinned to the SDK tag that carries the F-RAM routes and that document, and the exemption the route test kept for `/api/hardware/fram/*` is gone.

- **The Flasher offers the self-test and the erase of the F-RAM of the kinematic brain when the server announces them:** the preflight no longer refuses the erase outright; it reads `capabilities.fram_erase` of the version query (true only when the SPI bridge and the server both offer the operation, both off by default) and refuses with a reason when it is missing or the target is not the brain, whose main board holds the chip. A new panel in the Flasher has a self-test button and an erase button whose dialog asks for the word `ERASE` typed (the server and the bridge ask for it again); the option "erase the F-RAM after the flash" runs the erase after a successful hardware flash of the brain, and the confirmation of the flash says so. All the texts are in the eight languages.

- **The emergency stop watch and the F-RAM erase are options of the security panel:** the safety block has the interval of the watch of the physical emergency stop (`safety.estopWatchMs`: empty or 0 is off, otherwise 500 to 60000 milliseconds, applied on restart of the server; the environment variable still wins and locks it) and the switch that offers the F-RAM erase (`safety.framErase`, off by default, asks for a confirmation to turn on). A server that predates them shows neither, and a request leaves out the option the server has fixed by its environment.

- **The window of a slot of the stack bus is 64 identifiers in the Flasher addressing:** `slot_base_id` and `SLOT_WINDOW` follow the firmware (`0x600 + slot * 0x40`, the last slot at `0x7C0`); they were still 32 wide.

- **One stop state in the header, joining the physical emergency stop with the global stop:** the server pushes a `stop-state` message on the socket (right after the connection opens and at every change) and a badge beside the STOP button shows it: red `STOPPED` while the physical emergency stop (the frame on identifier `0x001`, as the kinematic brain holds it) or the global stop is on, green `Ready` once the physical stop is known to be released, grey `Stop not monitored` while the server does not watch it (its default). With several servers connected a stop on any of them wins and an unknown one is never read as ready; the tooltip names both stops, nothing is drawn before a server has said anything, a damaged message leaves the last state as it was, and the badge only reads: it never sends a stop. In the eight languages, with `panel_logic/stop_state.py` as the logic and `tests/verify_stop_state.py` as the check. Needs the server to watch the stop (`HYDRA_UMC_ESTOP_WATCH_MS`); not run against a real brain.

## [0.8.0.5] - The Flasher sends the board and the oldest bootloader the manifest names: the entry of an image in the manifest of the release may state `target` (the board the image is for) and `min_bootloader` (the oldest bootloader that may take it); the listing reads them

All notable changes to this project are documented here.

- **The Flasher sends the board and the oldest bootloader the manifest names:** the entry of an image in the manifest of the release may state `target` (the board the image is for) and `min_bootloader` (the oldest bootloader that may take it); the listing reads them (the binary entry wins over the component, a value the relay would refuse is dropped) and the flash request carries them, so that the flashing service refuses a foreign board or an older bootloader before it sends a byte. A manifest that states neither sends nothing, as before.

- **A switch for the relay of the live state of the twin in the server administration, in eight languages (off by default):** the new box `twinRelay.enabled` (locked when the server sets it from the environment) turns on `/api/twin/ws` on the server; until now only an environment variable did.
- **The Flasher checks an image before it goes over the real bus, in eight languages:** an image without a hardware id (a file picked from the disk) or without a readable version is no longer sent as id 0 and version 0.0, an image older than the installed version needs the downgrade choice to be ticked, and erasing the F-RAM is refused because the bridge has no command for it (the simulation alone honours it); the refusal is written in the log and nothing leaves the computer.

- **The Flasher shows the live progress of a flash over the real bus:** the server passes each line of the cycle (phase, page counts, percent, and the reason of an error) to administrator sessions, and the Flasher now shows it while its own flash runs, as the simulated flash does; a flash that another session runs never shows here.
- **A panel for the live state of the twin in the server administration, in eight languages (off by default):** with the box ticked the program opens the relay of the server (the session token as a subprotocol, since the twin's own socket asks for a header only the server sends) and shows whether the state is of the real robot or of a simulation, how many joints it holds, why there is none when the twin says so, and the vehicles it follows. A state older than the last one of the same robot is dropped, a refused session is not retried with the same token, a server that cannot pass the twin on says so, and an unreachable twin is tried again shortly. The choice is kept in the configuration file of this computer only, and nothing is ever sent to the twin.

## [0.8.0.4] - A setting for what the Live Activity of a robot shows on the lock screen, in Server Admin, in eight languages: the card is off by default and shows only the state of the robot; an administrator can raise it to the state and the progress, or to the whole panel

- **A setting for what the Live Activity of a robot shows on the lock screen, in Server Admin, in eight languages:** the card is off by default and shows only the state of the robot; an administrator can raise it to the state and the progress, or to the whole panel (the most there is), and the server applies the level before anything leaves it. Turning the card on or raising the level asks for a confirmation that says what the lock screen will show; lowering it or turning it off never asks. No level above the one the server allows is offered, a value fixed by the environment is locked, push being off is said, and the setting stays hidden on a server that predates it.

- **Preferences, under Ecosystem, in eight languages, with one scale for every text of the interface:** the size of the interface (85, 100, 115, 130 or 150 percent) multiplies every text size through a single function of the window (no text size is set by hand any more, and the scale is worked out again only when it changes), and the level the Help opens at; both are kept in the configuration file of the program, never sent to a server, and applied at once, and an unknown value there means the normal size. Reduced animations are not offered because this interface has no animation to reduce.

- **A Help by level, under Ecosystem, in eight languages:** ten step-by-step guides for the Setup screens and the administration of the server in three levels (basic, advanced, technical) with a search box that ignores case and accents; the steps take the names of the screens from the navigation, so a guide never names a menu entry that is called something else, the level a person chooses is kept in the configuration file (an unknown value there means all levels), and the Help needs no server.

- **A read-only panel of the arm state of the URTC tools in Server Admin, in eight languages:** for each robot and tool whether its power stage may act, who reported it and how old the report is, read through the server; a report older than the time limit is never shown as safe (an armed tool with an old report is a warning, a disarmed one is unknown), the dangerous rows come first, and a server without the safety zones service says the state is not available instead of showing an empty list. Nothing on the screen arms, disarms or stops a tool.

- **A switch for the loaded-model reports of the detection service in Server Admin, in eight languages:** off by default, it asks for a confirmation before turning on (the request carries the confirmation only then), is locked when the environment of the server fixes it, and stays hidden on a server that predates it.

- **Six Setup screens, under Ecosystem, that follow the configuration tabs of Studio, in eight languages:** the installed versions (this Suite, the server with its uptime and each program the server finds next to it, with the version it reports or "not reported"), the first-run checklist (the server answers, a controller, a robot, the second step of the account; what is done, the next step, and a step that could not be read is shown as not known and never as to do), the sign-in security (the checks of the second step and of asymmetric signing, and for an administrator the public state of the token signing keys, name and dates only, with a rotation that needs a switch that is off every time the screen opens and a confirmation), the remote access (the address with its QR code, a switch per kind of app that may find the server, and "close all" with a confirmation; an account that may not change the settings sees them locked), the state of the push notifications (administrators only; it only reads, because the server has no route to change them) and the history (the connections and, for an administrator, the audit record). The server has no route that tells the newest version or installs anything, so the screens say so and change nothing apart from the access switches and the key rotation. The sentences come from the same wording as Studio, `tests/verify_setup_screens.py` checks the logic and the eight languages without a window, and the shell check draws every screen against a stand-in server.

## [0.8.0.3] - A Map of the ecosystem, under Ecosystem, the same reading as the map of Studio: one tile per project grouped by family and coloured by what the scan and the probe of GET /api/ecosystem/status say (up, in error, down, unknown),... (and 1 more changes)

- **A Map of the ecosystem, under Ecosystem, the same reading as the map of Studio:** one tile per project grouped by family and coloured by what the scan and the probe of `GET /api/ecosystem/status` say (up, in error, down, unknown), with the totals, a filter by state, a search, and a mark where a project reports another version than its manifest (when an administrator turned on the health of the ecosystem; without it the map shows no drift). A switch, off until turned on and kept in the configuration file, adds to every tile what the project has been tried on (nothing recorded, a computer, a simulator, the bench, real hardware) and its open gaps, from the snapshot in `assets/maturity_ledger.json`; it says what was done and never more. It refreshes by itself while it is on screen and only reads. Texts in the eight languages; the logic is checked without a window in `tests/verify_ecosystem_map.py`, and the screen loads in `verify_qt_suite_shell.py`.

- **The planning view can ask for the kinematic check of a plan and shows the verdict `unchecked` as what it is, in eight languages:** a second button asks the semantic planner (`POST /plan/trajectory-check`, through the relay of the server) whether the moves are reachable and within the limits. When part of the plan is not shown (for example the orientation of the tool, which the replica does not solve) the verdict is painted in amber with the list of what was not checked, never as an acceptance; an accepted answer that lists something unchecked, or an unchecked one that lists nothing or a broken limit, is refused as malformed. The request joins the few the screen may make through the relay. Same behaviour as in HYDRA-UMC-STUDIO.

## [0.8.0.2] - Server Admin has the switches for what the services hand to the server, all off by default, with a confirmation to turn one on, in eight languages: the security card shows the faults of the machines, the outcomes of... (and 1 more changes)

- **Server Admin has the switches for what the services hand to the server, all off by default, with a confirmation to turn one on, in eight languages:** the security card shows the faults of the machines, the outcomes of reproduction scenarios, the status of the developer node, the verdicts of the anomaly detector (and their relay to the voice interface), the signed record of the voice commands and the check of signed trajectory proposals, plus the name of the file with the operators' public keys. Only what changed is sent (the `ingest` block of `PUT /api/admin/server-config`), with `confirm: true` exactly when a switch goes on or another keys file is chosen; a switch fixed by the environment of the server is locked and says so; the screen tells when the feeds that read the broker apply on the next start. Checks in `tests/verify_server_security.py`.

- **Server Admin shows the status of the developer node:** the latest status each developer node sent to the server (`GET /api/developer-node/status`), only as plain text, with a refresh and a check of the signed record that says whether its chain is intact or broken; while the switch of the server is off it says so instead of showing an empty list. Checks in `tests/verify_server_security.py`.

## [0.8.0.1] - Server Admin has a switch for the read-out protection level of a production flash, in eight languages: the security card shows production.rdpLevel of the server (off by default; level 2 is never offered), says whether the... (and 17 more changes)

- **Server Admin has a switch for the read-out protection level of a production flash, in eight languages:** the security card shows `production.rdpLevel` of the server (off by default; level 2 is never offered), says whether the environment locks it, and asks for a confirmation before turning it on, because only a full erase of the chip undoes level 1. It only records the choice; no flashing tool reads it yet. Same switch as in STUDIO.

- **Server Admin > Request limits per address:** the same section as STUDIO (the switch for the limiters of the server, on by default, and their eight numbers, each with its range and its source). Only what changed is sent, a number outside its range or that is not a whole number is refused before sending, a value fixed by the environment of the server is locked, switching the limiters off asks first, and the two warnings of the server are shown. A server that does not report the limits does not show the section. Eight languages; 14 more checks in the Server Admin verifier.

- **Submitted models show the credit they came with:** the list of Ecosystem > Submitted models has a column with the licence and credit the submitter gave (a dash when there is none), in the eight languages.

- **Wording corrections:** the Portuguese role column reads `Função` and the German board label reads `Platine`.

- **Server Admin shows and changes whether a real command needs a pass verdict of the twin:** the same section as STUDIO (`GET` and `POST /api/hil-bridge/settings`, the switch `require_twin_pass` of the HIL bridge): off by default, a confirmation before any change, what the bridge would refuse (locked on, no twin key or robot, no identity key) said before saving, nothing shown when the server has no such bridge, eight languages, and `tests/verify_hil_bridge.py` for the logic.

- **One folder for the 3D model library, shared with STUDIO and the STL editor:** with `HYDRA_UMC_LIBRARY_DIR` set to an existing folder (the layout of `assets/meshes`: category / model / files) the meshes, the heated beds, the racks and the vacuum tables are read from it, and the mesh package (`python -m hydra_suite.mesh_pack ensure | prepare`) never installs over it (`status` and `check` still compare). Unset (the default), or naming something that is not a folder, nothing changes. The sentence the command line prints is in the eight languages; `tests/verify_library_dir.py` checks it.

- **Server Admin lists the proposals of the node watchdog and lets an administrator decide them:** the same section as STUDIO (`GET /api/ops-agent/proposals`, `POST /api/ops-agent/proposals/decide`): approving asks for a confirmation and sends `confirm: true`, rejecting needs none, the decision is made in the name of the signed-in account, the last decisions are listed, nothing is shown when the server has no channel to the watchdog, eight languages, and `tests/verify_ops_proposals.py` for the logic.

- **Server Admin shows the identity of the server in its calls to the services:** the same section as STUDIO (`GET /api/admin/service-identity` and the switch `auth.serviceIdentity.enabled`): whether the server presents its signed token to the services, whether its key can sign, which services take the identity, which keep a verifier of their own and which do not yet, and the safe order of the steps. Off by default, a confirmation before turning it on, a warning when turning it off, nothing shown when the server has no such route, eight languages, and `tests/verify_service_identity.py` for the logic.

- **Server Admin shows and changes whether the approval of a plan needs the person who is signed in:** the same section as STUDIO (`GET` and `POST /api/semantic-planner/settings`): on by default, a confirmation before relaxing it, nothing shown when the server has no planner set up, eight languages, and `tests/verify_planner_identity.py` for the logic.

- **Server Admin shows whether the settings sent to the machine bridges can be signed:** under the switches of the machine bridges it lists, for each bridge, the state of the key that signs its settings (ready, not made yet, or unusable), when a message was last signed and the path of the key file, never the key, as STUDIO does. In the eight languages (Portuguese from Portugal). 3 more checks.

- **Server Admin shows the switch of the connector hub gate that answers a caller without identity:** it reads and changes `allowLoopbackNoIdentity` of the hub through the server (`GET` and `POST /api/connector-hub/gate/settings`), as STUDIO does. It is off by default, turning it on asks for a confirmation, it says whether the change is kept in the hub settings file or only until the hub restarts, and nothing is shown on a server that has no such gate. Eight languages.

- **Wording corrections:** the Italian clear-log and module-reset buttons read `Pulisci` and `Reimposta` (clear and reset, not delete and restore) and the way back to the first menu reads as a way back to the start in Italian, German, French, Portuguese and Chinese instead of the root.

- **The firmware downloader reads the release assets of HYDRA-UMC:** the images are no longer in the repository, so the manifest, each image and its signature file come from the latest release, and a downloaded image is refused when its SHA-256 (from the manifest or the one GitHub states for the asset) does not match; URTC keeps being read from its repository, with the same checks as in STUDIO.

- **Server Admin > Machine bridges:** the switches of BRIDGE-DROIDS (`globalStop`, `cutOnGlobalStop`), BRIDGE-UAV (`missionUploadEnabled`), BRIDGE-AMR (`publishState`, `publishOpcua`, `zoneInterlock`, `zoneUnknown`) and BRIDGE-OPENPNP (`boardCode`), each with its value, its source, its default and the name the bridge reads on its own host, the same as in STUDIO. Only what changed is sent, turning on a risky function asks first, and the screen says whether the gateway that carries the values to the bridges is on. A server that does not report the switches shows no section. The texts are in the eight languages.

- **Server Admin > Sign-in tokens:** choose how the server signs the login tokens (HS256 with the shared secret, the default, or EdDSA with public keys published at `/.well-known/jwks.json`), keep or refuse HS256 tokens during the switch (asks first, since the sessions that hold one must sign in again) and rotate the signing key (the previous one stays valid for the overlap). An option fixed by the environment of the server is locked; the sentences are in the eight languages.

- **The settings tree is saved with `PUT /api/settings` and `If-Match`:** the program keeps the ETag of the last read and sends it back (always over REST, so the condition travels with the save); when the server answers 412 or 428 it reads the tree again, sends the save once more if the server still holds the tree it last received, and otherwise loads the server's version and tells the operator, in the eight languages, to apply the change again. A server without `PUT` is saved with `POST` as before.

- **The audit record knows the motion and model-submission entries:** `robot-motion` (play, pause, stop, trajectory, table, speed, tool, valve, pump and the jog stream) and `model-submit` have a name in the eight languages, appear in the type filter, and the keys of their detail (command, points, table X and Y, model, category, replaces, meshes, reason) are shown with a translated name.

- **Server Admin > Safety limits has the interval of the audit of the jog stream:** a whole number of seconds from 0 to 3600 (10 by default), saved with the other limits; 0 leaves the jog stream out of the audit record while the discrete commands are always recorded.

## [0.8.0.0] - An editor of the tier plan of the data lake, a fourth view of the trajectory and the coordinates of a point edited through the inverse kinematics, and a check of the signature of the firmware before it is sent to the flashing service

- **The Flasher checks the Ed25519 signature of a firmware image on this computer before sending it to the flashing service:** until now the signature was only passed on and checked by the service and the bootloader. Now the program rebuilds the signed header (board, version, size, CRC and vectors of the image), verifies the signature with a verifier written in pure Python (`hydra_suite/ed25519_verify.py`, no new dependency; checked against the RFC 8032 vector and, where installed, OpenSSL) and refuses an image that is unsigned, has a bad signature, comes from another key or belongs to an unknown board or version, saying why in the log. The public key is read from a file whose path is in the configuration (`firmwareSignature.publicKeyFile` in `hydra_suite_config.json`, by default `firmware_public_key.txt` next to it; 64 hexadecimal digits or 32 raw bytes); only the path is stored, never the key. The security settings page shows the path, the fingerprint of the key and the state of the key file, and has the switch for the check: on by default, turning it off asks for confirmation, shows a warning on the page and writes one in the log of every flash. A file picked from disk carries no board, version or signature, so it is refused while the check is on. Texts in the eight languages; `tests/verify_firmware_signature.py` uses keys generated by the test itself.

- **Bench test script:** `docs/BENCH_TESTS.md` lists the checks of the packaged program, the tester and the game controller that need a board and a PC, all marked not executed.

- **A fourth view of the path of a trajectory that turns around it, and a point that moves to a typed position:** next to the views from above, the side and the front, the path is drawn from a point of view that turns in steps (left, right, up, down; the starting angles and the step are in `assets/trajectory_view.json`). Selecting a point shows its X, Y and Z in millimetres; typing new ones and pressing the button finds the joints that bring the tool closest with the inverse kinematics of the model and replaces the first three joints and the position of the point. A position the model cannot reach (the tool would miss it by more than the tolerance of the Work import) leaves the point as it was and says by how much it misses; a model with no kinematics here is told so. Texts in the eight languages.

- **Editor of the tier plan of the data lake, in the Telemetry screen (administrators only):** a table of levels (kind, field, raw time, rollup width, narrow rollup width and the two retentions) that reads the plan through the server and saves it with a check first. The rules are strict and are the data lake's own, applied while typing: the rollup width is not longer than the raw time, no retention is shorter than the raw time, the narrow retention is not longer than the rollup retention, the narrow width divides the rollup width, no level is listed twice and every kind exists in the data lake. Each problem is written next to its cell in the eight languages and Save stays disabled while there is one; the data lake has no option to relax the rules, so the screen has none either. Saving asks the data lake what it would do (nothing is written), shows the effects, and asks for a confirmation that sends the hash that was read, so a plan changed by somebody else is refused. The control that turns real deletion on is disabled unless the operator started the data lake with that option. Checked against a simulated server in `tests/verify_downsample_plan.py`.

- **The README shows screenshots of the window** (overview, robot control, Flasher Studio, Tester Center and safety limits), taken with made-up sample data by `tools/capture_screenshots.py`; the list and the captions in the eight languages are in `docs/screenshots.json`.

## [0.7.9] - A swarm view of every robot of every server, a combined mode, a path viewer with a check before Play, a check of versions against the published manifest and the trusted networks switch

- **A swarm view:** *Swarm* in the navigation (a switch, off by default) lists every robot of every connected server at once: server, robot, model, live, simulated or offline, playing or paused, who holds its reservation and with which robots it is combined, with filters (answering, playing, needs attention), a search, a STOP for the whole swarm and one for each server, and a button that makes a server active and selects the robot. Whatever does not answer keeps a row of its own. The limits are in `assets/swarm_view.json`.

- **The combined mode:** in Robot Control, a switch (off by default) lets the operator choose the robots that move together with the selected one (`combinedWith`, sent as the `combine` command under the reservation and If-Match rules); a line always says what the selected robot is combined with or led by. The list never repeats an id, never holds the robot itself and stops at the limit of the file.

- **A path viewer and a check before Play:** the Trajectory panel draws the path from above, from the side and from the front, moves and duplicates points and sends them to the robot as its trajectory. With the switch *Check the path before Play and Send* on (off by default) Play and Send first show that path with the joints outside their ranges and the steps that swing a joint too far, and ask. The numbers are in `assets/trajectory_view.json`; the same rules as the check of HYDRA-UMC-STUDIO.

- **A check of versions:** *Ecosystem > Updates* compares this program and each connected server with the newest version in the manifest of its repository (the source HYDRA-UMC-UPDATER reads) and checks the API version each server speaks. It reads GitHub only when the button is pressed, after a switch (off by default) is turned on, and installs nothing. The addresses and the lowest API version are in `assets/update_check.json`.

- **The audit record knows every kind of entry:** the filter and the names of the types now include the global stop released, robot enabled or disabled, bridge commands, job dispatcher options and reload, notification devices and the remote access policy, in the eight languages.

- **Trusted networks in Server Admin:** the security card gets the `trustedNetworks.enabled` option (off by default, locked when the environment fixes it) with where its value comes from, the same as in STUDIO, in the eight languages.

- **A refused HOME / RESET says so:** the sentence for a home the server refused (the pose is not the home pose of its model, or a joint would leave its range) says the robot did not move, in the eight languages.

- **Wording aligned with STUDIO:** ten texts that read differently from STUDIO although they mean the same (delete, joints, memory usage, the CPU load, the failed login and others) now use the words of STUDIO in every language.

## [0.7.8] - One module for the session of a server, local and global settings by role, the edits of a robot as commands, one scheduler for the pollers, one GL context for the 3D views and the state of the reload of the job dispatcher

- **The state of the reload of the job dispatcher in Server Admin:** next to the replanning options a line says what came of the request to read the dispatcher file again (pending, applied, failed or not configured), read from `jobDispatcher.replan.reload`, in the eight languages; after a save the screen asks the server again every two seconds until the dispatcher has answered.

- **One module for the session of a server:** who is signed in, the token and the refresh token, the role, the refusal of the credentials and the wait the login limiter asks for are one object (`net/session.py`) with the rules that read it, instead of loose fields of the connection changed from half a dozen places.
- **Local and global settings by role:** an account that is not an administrator no longer sees the screens that change the global settings (modules, racks, cameras, the models of the catalog) as if it could use them: they are greyed out with a note saying that only an administrator changes them.

- **The edits of a robot as commands:** enabling, resetting and resizing the XY table is sent as the `xyTableConfig` command, under the reservation and If-Match rules of every other command, instead of rewriting the whole settings tree where the last writer wins; a server that predates the command gets the tree as before. The plan that decides which commands say a change (`robot_edits.py`) is the one HYDRA-UMC-STUDIO makes.
- **One scheduler for the pollers:** the ten timers that asked the server for what a screen shows are jobs of one scheduler (`scheduler.py`) driven by a single timer, and only the jobs of the screen on view run.

- **One GL context for the 3D views:** the views draw one after the other in a single offscreen context and share the program and the buffers of every mesh set, instead of each view creating a context and loading its own copy of the meshes.
- **One table of joint ranges and home poses:** `assets/kinematic_data.json` is read by this program and by HYDRA-UMC-STUDIO instead of two tables typed by hand; a check compares it with the kinematics of every model and, when both repositories sit side by side, with the copy of STUDIO.

## [0.7.7] - A Planning and operation screen under Ecosystem and the job dispatcher options in Server Admin

- **A Planning and operation screen under Ecosystem:** the same five functions as STUDIO (dry run of a plan, estimates of the job dispatcher, remaining useful life, reader of `train plan --json`, state of the window statistics of the data lake), with the same checks, in the eight languages. The client only makes those exact requests through the relay of the server.

- **The job dispatcher options in Server Admin:** the same card as STUDIO with the switch and the robot map of the delivery of the stop requests and the two options of the replanning, in the eight languages, with the same checks and confirmations.

## [0.7.6] - The 3D models from one downloadable package, a panel of the health of the ecosystem, the version of the client in its identity and switches in Server Admin

- **The client identity carries the version:** every request now sends `X-Hydra-Client: suite/<version>` (for example `suite/0.2.8`) instead of the bare type, as the Android app does. The server compares the type only, so access is opened and closed exactly as before, and keeps the version apart for the history of connections. A version the server would not take (1 to 24 of `0-9 A-Z a-z . _ -`) is left out and the header is just `suite`. New `tests/verify_client_header.py` (the value, what the server reads of it, versions that are refused, a request really sent); `tests/verify_stop_all.py` reads the value from the same function.

- **A switch for the remaining-useful-life relay in Server Admin:** the security card gets the `rul.enabled` option (off by default, locked by the environment like the others) that lets operators use the remaining-useful-life estimate of the AI dashboard through the relay of the server. Texts in the 8 languages; checks added to `tests/verify_ecosystem_health.py`.
- **The 3D models leave the repository tree:** the 847 meshes shared with HYDRA-UMC-STUDIO (221 MiB) are fetched, on the first `python main.py`, `run.sh`, `run.bat`, build or test run, from one verified package (SHA-256 pinned in `meshes.pack.json`, published in HYDRA-UMC-MESHES) into `assets/meshes/`, and the source defaults to `auto`. The package is kept in `~/.cache/hydra-umc/meshes` (or `HYDRA_UMC_MESH_CACHE`) and reused; without a network, copy it there or give its path in `HYDRA_UMC_MESH_PACKAGE`, and a failed download says exactly that. `build_exe.bat`, `build_exe.sh` and `HYDRA-UMC_SUITE.spec` fetch the models before PyInstaller packs `assets/`, so the built program and the installers carry them; the offline verifiers fetch them first and the CI downloads and verifies every mesh (with the package cached between runs) before them. A zip of the repository no longer carries the models. See `docs/MESH_PACKAGE.md`.

- **Ecosystem health:** a new panel under Ecosystem shows one card per service of the ecosystem, the most serious first (state, why, the version it reports against the version expected, how long since it last answered), with filters by state and by another version. Notices say when the TLS certificate of the server is about to expire or has expired, when a service is down or degraded, and when a service reports another version than its manifest. It reads `GET /api/ecosystem/health`; a server that does not offer it (or where an administrator did not turn it on) gets a plain sentence, so does an account that may not read it, and a failed read keeps the last good answer on screen. The screen never shows a port, an address or a unit.
- **A switch for it in Server Admin:** the security card gets the `ecosystemHealth.enabled` option (off by default) with where its value comes from; it is locked when the environment of the server fixes it. It never asks before it is turned on, because the route is read only.

- **A test with a simulated server:** `tests/verify_ecosystem_health.py` runs the panel and the switch against a small HTTP server on this machine, including a plain 404 page, a 403, a failed read and answers with damaged entries. The new route is listed in `tests/fixtures/rest_routes.json` and, until the shared contract has it, in the routes the contract check skips.

## [0.7.5] - Two more security switches in Server Admin and the meshes from one downloadable package, off by default

- **Two more security switches in Server Admin:** a new "Installation and camera passwords" card lets an administrator keep the password of an IP camera out of the command line of its process (`camera.credentialsViaEnv`) and let a new installation switch TLS on by itself (`install.newInstallTls`). Both start on the safe side, show where their value comes from, are locked when the server environment fixes them, appear only when the server offers them, send only what changed and ask before lowering the protection. Texts in the eight languages.

- **The meshes can come from one downloadable package:** `meshes.pack.json` pins the SHA-256 of a package and of every mesh, and `python -m hydra_suite.mesh_pack` (`status`, `check`, `ensure`, `prepare`) can bring the meshes of the tree to that state. The source is chosen in `mesh_pack.config.json` or with `HYDRA_UMC_MESH_SOURCE`: `local` (the default, nothing changes and nothing is downloaded), `auto` (the local meshes are used when all are present, only the missing ones are fetched) or `download` (every mesh is checked by its hash). A package that does not match installs nothing; only `https` addresses are accepted. `run.sh` and `run.bat` call the silent `prepare` step. Messages in the eight languages; verified in `tests/verify_mesh_pack.py`. See `docs/MESH_PACKAGE.md`.

## [0.7.4] - The history of connections, the exposure and connection switches in the server security screen, the routes the app calls fixed by a test and an updated certificate bundle

- **The certificate bundle is updated:** the pinned certificate-authority bundle moves to its latest release, which fixes a reported weakness in the previous one.

- **Exposure and connection switches in the server security screen:** four more options of the server appear in one card, "Exposure and logs": open camera pictures, a token in the WebSocket address, blanking of secrets in the log and the signature of a confirmed spoken request. All start on the safe side, show where their value comes from, are locked when the server's environment fixes them, appear only when the server offers all four, send only what changed and ask before a protection is lowered. A fifth switch keeps the address and user agent of each client in the connection history (off by default; turning it on asks first).
- **Connection history:** the clients panel now also shows the clients the server has seen (kind, user, version, open sessions, sign-ins that worked or were refused, last seen) and the latest sign-ins and sign-outs, read from the connection routes of the server, with a plain message when the server is too old to offer them or the account may not see them. Texts in the eight languages; verified in `tests/verify_server_security.py`.

- **The routes the app calls are fixed by a test:** `tests/test_rest_routes.py` lists every server route used by the sources in `tests/fixtures/rest_routes.json` and, when the shared contracts sit next to this repository, checks that each one exists in the server contract.
- **Portuguese wording:** "inacessível" instead of "inalcançável" for an unreachable URTC or hardware target.

- **Two more switches in the server security screen:** whether `GET /health` answers without a sign-in (off by default; opening it asks first) and whether the server announces a global stop on the MQTT bridge (off by default). Each shows where its value comes from, is locked when the server's environment fixes it, and appears only when the server offers it. Texts in the eight languages; verified in `tests/verify_server_security.py`.

## [0.7.3] - Safe mode of a robot, pytest running the verifiers, the progress of a CAN flash, state changes at most 20 times a second and the unit of a mesh declared by its model

- **The progress of a CAN flash cycle reaches the connection:** the server relays each progress line to admin sessions as a `canota_progress` message; the connection now keeps the latest line (`last_canota_progress`) and announces each one with the `canota_progress` signal, so a flasher view can show the live phase and percentage while the flash request is pending. Before, the message was dropped. 1 new verifier.

- **pytest runs the verifiers in the CI:** `tests/test_offline_verifiers.py` runs every verifier script as its own test under the headless Qt platform, so the report names the verifier that failed. The verifiers stay scripts and `python tools/run_offline_verifiers.py` still runs them all without pytest.
- **The installer is documented as not signed with Authenticode:** the README and `installer/README.md` say that Windows SmartScreen may warn and that a SHA-256 checksum and an Ed25519 signature of the installer are published next to it in the release, with how to check both.

- **Safe mode of a robot:** the reservation row of the robot panel has a Disable button (the robot stops, its valves and pumps go off and the server refuses everything but STOP; a `Safe mode - disabled` badge shows it) and, for an administrator, an Enable button that asks first. The server keeps enabling off by default, so the Server Admin screen has a new switch (`Allow a client to enable a robot that is in safe mode`, with a confirmation before it is turned on); a refused command says in its own sentence why (robot disabled, enabling not allowed, administrator required), in the eight languages.
- **The panels get a state change at most 20 times a second:** the first change goes out at once and the ones that follow inside 50 ms become one delivery of the latest state (`STATE_WINDOW_MS`; 0 turns it off).

- **The unit of a mesh is declared by its model:** the `metadata.json` of every shipped model says `mm` or `m`, the mesh loader reads it, and only a model that declares nothing falls back to the size check; a check compares each declaration with that size check.

## [0.7.2] - Two-step sign-in, numbered motion commands and three more switches in Server Admin

- **Two-step sign-in:** Server Admin has a Two-step sign-in card for the signed-in account (off until its owner turns it on): the password, then a QR code of the otpauth address (drawn by a small encoder in hydra_suite/panel_logic/qr_code.py that makes the same symbol as the web program) and the key to type by hand with a copy button, the first code, and the ten one-time recovery codes shown once. Turning it off asks for the password and a current or recovery code. The server-credentials dialog has a field for the code of an account that has the second step on (kept in memory for that one sign-in, never saved), and Ecosystem > Users has a button that removes the second step of an account that lost both the phone and the recovery codes. The requests of the second step are not repeated after a renewed session, so a wrong password or code counts once. In the eight languages; a verifier of its own.

- **Motion commands are numbered:** a jog, a table move, a joint move and a stop carry a rising number, so the server can refuse a jog that arrives after a later stop; a refusal for arriving out of order has its own message in the eight languages and a test of its own.

- **README in the universal layout:** the README and its seven translations follow the layout that the four families share (22 sections in a fixed order), with an architecture picture and a repository-structure picture drawn from `docs/architecture.json` and `docs/structure.json`; the CI validator checks both pictures and the file tree.

- **Server Admin has three more switches:** whether a voice reply repeats what was said, the least confidence of the speech recognizer before a request that starts a movement is accepted, and the MAVLink 2 signing key file with the switch for unsigned messages. Each shows where its value comes from (the environment of the server wins and locks the field), asks for a confirmation before the protection is lowered, and is written in the eight languages. The defaults are the conservative ones. Tested.

- **The layout of the README is checked in the CI:** the validator runs `tools/universal_readme_check.py` and lists, as a warning, what differs from the universal layout of the README.

## [0.7.1] - Server Admin sets up the MQTT bridge of the server and signed firmware flashes

### Firmware and protocol

- **Signed firmware flashes.** A flash sends the patch of the image version, its Ed25519 signature (from the manifest or the `.sig` file next to the image) and, when the image is older than the installed one, the installed version, as the bootloaders of the HYDRA-UMC boards require. The users panel offers the read-only `viewer` role, and a viewer session, like an operator one, does not try to send the settings tree. `SLOT_FRAMES` names the frames of a slot's window of identifiers.
- A Work with points the arm cannot reach is no longer loaded blindly: a new module, `hydra_suite/reach.py`, gives the position of the tool of the 24 models with a kinematic chain (checked against the values of the web client's own kinematics) and the inverse of it, a point that is not already in the joints of the robot (joints of the generic arm, or an x, y, z pose) is turned into joints of the model, and a Work with points further than 5 mm from what the model can reach is refused with those points and how far they are. The same Work can be loaded scaled about the base of the robot to the largest factor (in 5 % steps) at which every point fits, after confirming; when no factor fits, only the fewest-out-of-reach option is offered. Points saved from this program now carry `motionType: model-joints`, so the web client reads them as joints of the robot instead of the generic arm. The inverse runs off the interface thread. Messages in the eight languages and `verify_reach.py`.
- Servers can be remembered: tick *Remember* when adding a server or editing its credentials. The address, nickname and user name go to the configuration file and the password to the secure store of the operating system (Windows Credential Manager, macOS Keychain, Secret Service) through `keyring`, never to the file; without a secure store the password is asked again. *Remember* is ticked by default when a server is added (untick it to keep nothing), removing a server forgets it, and the dependency is pinned in `requirements.txt`.

### Programs and windows

- **New Ecosystem > Submitted models panel.** Lists the models the URDF and STL editors submitted to the server (`GET /api/models`, sent with the session, newest first) and saves the URDF of one (`GET /api/models/:category/:slug/download`) under a plain file name; the meshes stay on the server. A server that asks for a sign-in, fails or does not answer says so. This brings the same screen of HYDRA-UMC STUDIO to the SUITE, in the eight languages (33 panels, 41 verifiers).

- **An operator's edits of the settings tree are no longer sent.** The server takes the whole tree (`POST /api/settings`, the `settings` message of the WebSocket) only from an administrator, so every edit of an operator's session was refused. It now stays in the window, nothing is sent, and a notice says so once (in the eight languages). The robot commands are unchanged.
- **Server Admin: the access options of STUDIO.** Who may use the local AI relay (any signed-in user or administrators only), whether the host information asks for a sign-in (turning it off asks first), TLS with the paths of the certificate and key and its fingerprint, and the Bluetooth LE service of the server (off, state only, or state and commands, with the encrypted link it asks for by default; allowing commands without it asks first and the warning of the server stays on screen). Each option shows where its value comes from, one fixed by the environment of the server is locked, and a server that predates the options (or only the Bluetooth service) shows what it has. The screen scrolls. In the eight languages, with the texts of STUDIO.

- **New Ecosystem > Users panel (administrators only).** Lists the accounts of the server (`GET /api/users`), creates them with a role of administrator or operator, changes a name, a password or a role, and deletes an account after a confirmation, in the eight languages. The password rule of the server (8 characters) is checked before anything is sent, and the refusals of the server (a name already taken, the last administrator, an account that no longer exists) are explained in the language of the interface. This brings the account management of HYDRA-UMC STUDIO to the SUITE. The counters of the READMEs follow (32 panels).
- **Conditional writes.** Every reservation, release and robot command carries the revision of the robot this program last saw (`If-Match`, kept per robot and per server from the answers of the server and from `GET /api/robot/:id`). When someone else changed the robot in between, the server answers 412: nothing is applied, the robot is read again so the screen shows what it is now, and a notice says so in the eight languages. STOP is never conditional, a write is not conditional while another write to the same robot is on its way, the renewal of one's own reservation and a take-over are never conditional, and saving the whole tree forgets the revisions. A choice under the list of reservations (kept in the configuration) selects Standard (reservations, the table and the one-off commands; the default), Strict (everything but STOP) or Off.

- **New Ecosystem > Audit record panel (administrators only).** Reads `GET /api/audit`: filter by type and robot and by number of lines, the newest line first with the account, window, address, robot, outcome and detail, export of the lines as stored (`.jsonl`), and a chain check done twice: by the server over the whole record (`?verify=1`) and by this program over the lines it was given (every SHA-256 is computed again and every pair of neighbouring lines must be linked). It says why when it can not read (not an administrator, older server, record switched off or locked off).
- **The server pushes the reservations** (WebSocket message `claims`): the Robot Control panel follows them at once, including the arming of the jog, and the poll of `GET /api/claims` rests while a push is recent.
- New check `verify_conditional_audit.py` (the rules and a real HTTP server on localhost) and new sections in `verify_qml_panels.py` for the audit panel, the setting and the table jog. The counters of the READMEs follow (39 verifiers, 31 panels).
- **The classic window is gone; Qt Quick is the only interface.** `python main.py` starts it (there is no `--qtquick` option any more), and the code of the classic window (`QMainWindow` with dockable panels, its widgets, dialogs, style sheet and layout memory), its tests and its documentation are removed. What the panels need that does not depend on a window moved to `hydra_suite/panel_logic/`, and the navigation to `hydra_suite/nav_items.py`.
- What only the classic window did now exists in the Qt Quick interface: the Robots Catalog (filters, enable switch per model and a 3D preview) and the System Supervisor (tiles, per-core bars, charts of CPU, memory, temperature and network, processes) replace the two placeholders; Robot Control has play / pause / stop, the tool (asks first), valves and pumps; the Trajectory panel exports and imports Works; the camera media panel saves a picture or recording to a file; the application menu (language, support bundle, keyboard shortcuts, About) and F11 full screen; closing the window waits for the connections to close.
- Reservations: this program picks a controller id when it starts and sends it with every claim, release, jog arming and command. The Robot Control panel has an access bar to reserve or release the selected robot (renewed while kept), see who holds the others, and, for an administrator, take one over after confirming. A refusal because of another account, the same account on another controller, a missing controller id or a jog that was not armed reaches the screen with its own sentence in the eight languages.
- What a server reports back (a refused command, a jog above the limit, a lowered bed target) is shown in a notice that stays until it is dismissed or 20 seconds pass; before, the interface never showed those messages.
- Safety limits: the size of a jog and the hottest heated-bed target are read from the server (`GET /api/safety-limits`) and a jog above the limit of the model is not sent. A new **Safety limits** panel (administrators) edits them by model, with the optional arming of the jog (off by default, with an **Arm jog** button) and the mandatory controller id; every value is checked against the ceilings of the server before it is sent.
- Heated bed: the target follows the ceiling the server reports for the model, switching the solid-state relay on (230 V) asks first, and the endstops of the Kinematic Brain Stage are shown as the inputs they are instead of buttons that write them.
- The Kinematic Brain Stage panel keeps working on a half-filled controller record in the Qt Quick interface too (it only did in the classic window), and the Overview robot rows no longer raise a QML error.
- New checks: `verify_access.py`, `verify_access_network.py` (against a real HTTP server), `verify_credentials.py`, `verify_bridge_access.py` and `verify_qml_panels.py`, which loads the real QML, opens every panel and fails on any QML warning.
- The application menu exports a support bundle (a zip with the versions, the list of servers and the client log). Passwords, user names and tokens are left out, and anything in the log that looks like a credential is hidden.
- Changing the tool of a robot asks for confirmation before it is sent, like the web dashboard does, and declining puts the selector back (message in the eight languages).

### Tests, builds and checks

- Building no longer changes the version; raising it is the explicit `bump` command (`python tools/hydra_project_tool.py bump`). The build scripts only report the version they built, and CI fails if a build script runs a bump.
- The build and run scripts use the Python of the `.venv` directly instead of an activate script, and create the venv with the `py` launcher when there is one; CI fails if a script activates a venv.
- The messages the connection shows in the status bar (a refused write or command, a command that was not applied, a failed login, a STOP that did not get through, the first fetch) come from the language files in the eight languages instead of English literals, and a test fails if a new one is typed into the code.

### Documentation

- **Server Admin sets up the MQTT bridge of the server** (off, publish the state, or publish the state and carry out commands; broker address, topic prefix, user name and the account that carries the commands out), in eight languages, as STUDIO does. The passwords are never entered here, a value fixed by the environment is locked, and turning commands on asks for a confirmation first. It applies when the server restarts.

### Other changes

- `.trash/` is ignored by git (the model editors create it inside the mesh folders).
- **The UR3, UR5 and UR10 inverse kinematics use the chain of the drawing as it is.** The wrist offsets the Work import used to override are gone; the chains of both programs are pinned to the official Universal Robots DH tables and to shared reference poses.

- **The reach tolerance of the Work import is a setting.** `work_reach_tolerance_mm` in `hydra_suite_config.json` (0.5 to 50 mm; 5 mm when it is missing or out of bounds). A Work without a motion type (portable, like STUDIO's) is converted to joints of the selected robot on import, and a notice says how many points were converted.
- **The XY table jog is one atomic `table` command** to the position reached (checked as a whole against the limits of the model before it is sent, refused for a robot in Sim, applied locally at once and put back if the server refuses); a server that predates the command is detected and gets the jogs that did the same before.
- Live / Sim switch per robot (Live by default, kept in the configuration, and a choice to start the robots with no setting in Sim): in Sim, jog, play, reset, tool, valve and pump commands never leave the program, and STOP, pause and the harmless settings still do. Applying a recorded point is now a jog command, so Sim, the limits and the arming apply to it.
- The joint sliders follow the range of the model (twelve models publish one; the others keep -180 to 180) and a value beyond it is clamped. A Work with points outside the range of the robot is refused as a whole, with the list of those points.
- In Sim, loading a trajectory and changing the speed are refused too (the commands `trajectory` and `speed`), besides jog, play, reset, tool, valve and pump; STOP, pause and the harmless settings still go through. The Sim messages say "move or change".

## [0.7.0] - Streamed downloads, panels that poll only while shown, and documentation that matches the code

- Saving a camera recording or snapshot streams it to disk in chunks (a long timeout for reading, a temporary file that replaces the destination only when the whole answer arrived) instead of holding the whole file in memory under a 10 s limit; a failed save says so in the panel and leaves nothing behind.
- The telemetry panel warns when a query has no source, kind or field filter (several series are drawn as one line) and when the result reached the 1000 points the service returns at most; texts in the eight languages.
- The Kinematic Brain panel and the ATC panel no longer fail on a half-filled controller record (missing revolver fields, shorter fan / pump / valve lists, a grid that is not text).
- The installer README says the `language` folder is shipped and must be present after installing.
- Pollers (admin clients, admin logs, camera status, system supervisor) run only while their panel is shown, in the classic window and in the `--qtquick` shell, instead of asking the server all the time.
- Robot selectors and camera fields stay calm under live updates: a combo box is rebuilt only when its list changed, and a camera field being typed in is not overwritten by an incoming state.
- Writes of the settings tree are rate limited to one per 150 ms per server while a slider or spin box is dragged (the first goes out at once, the rest become one write of the latest state, and the last one is sent when the window closes); the ATC slot rows and the position editor being typed in are kept when a refresh changes nothing they show.
- Dialogs no longer run a nested event loop inside a coroutine (About, camera media delete, work export and import): they open without blocking and hand the answer to a callback.
- The error texts of the work export and import, the XY table axis names, the table axis labels of the rack and ATC panels and the machine names in the "enable module" buttons come from the language files.
- The XY table size and jog controls are shown as unavailable, with the reason, until the table has been created with Reset, instead of ignoring clicks.
- The rotary knob turns with the mouse wheel only after it was clicked, so scrolling a panel does not move a joint, and it sends a value only when it changed.
- On macOS the 3D viewport asks for an OpenGL 3.3 core context before the application starts.
- The executable carries the `images` folder (window icon, logo) and, on Windows, its own icon; the build scripts number their steps in order, `build_exe.bat` no longer waits for a key when the installer script calls it, and a repeated check of the version bump was removed.
- The smoke scripts read the login from `HYDRA_UMC_USER` and `HYDRA_UMC_PASSWORD`, and `smoke_test_app.py` fails when it cannot connect; `verify_qt_suite_shell.py` is part of the offline verifier run and states which two panels still show a placeholder.
- The READMEs state the real number of verify scripts and of ported panels (27 of 29), describe the command deck as it is, and a verifier keeps those numbers in step with the code; the changelog sections that had no version are placed under the release they belong to.
- New verifiers: `verify_live_updates.py`, `verify_damaged_panel_data_and_downloads.py`, `verify_no_nested_loops.py`, `verify_build_scripts.py` and `verify_readme_facts.py`.
- Closing the window now waits (up to 3 s) for every server connection to be closed before the window goes away; a socket that fails to close, or a server that is stuck, no longer keeps the others open or leaves "Task exception was never retrieved" in the log.
- Connecting to or leaving a server runs as a logged background task: a failure is written to the log instead of being lost.
- The camera media list reloads when the active server changes or a login completes (the panel is built before any server is connected, so it used to stay empty), and an answer from a server that is no longer the active one is discarded.
- The heated bed and vacuum table catalogs fall back to one built-in model when `catalog.json` is missing, damaged or has no usable model, instead of stopping the program at start.
- The telemetry chart leaves out points whose value or time is null, text, NaN or missing instead of raising, and the statistics use only those points.
- Documentation: the READMEs now say the window starts maximized (F11 toggles fullscreen), that the CI runs Python 3.12, what `build-test` really does, and that the servers are HYDRA-UMC SERVER; the build script comments list every Qt module the program uses.
- New verifiers `tests/verify_shutdown_and_media_reload.py` and `tests/verify_tolerant_assets_and_telemetry.py`.
- The banner follows the animated style of the ecosystem banners, with the name, the kind and the technologies of the project.
- Added `tools/hydra_project_tool.py`: the same `validate`, `test`, `version`, `status` and `bump` commands in every repository. The checks run with `HYDRA_UMC_CI=1` and fail if the version changes; only `bump` changes it.
- The live connection no longer falls back to `/ws?token=`: the token travels only as the `hydra.bearer` subprotocol, which every server since the subprotocol was added answers and which the server now requires (it refuses the address form by default). A server that does not answer it is reported as a failed connection instead of being handed the token in the address. `ServerInfo.ws_url()` no longer takes a token.

## [0.6.9]

- Maturity is functional: nothing here has been verified on real hardware yet.
- The READMEs say, in the eight languages, what is planned and what has only been tested against fakes, emulators or fixtures, and carry a short safety and security status note.

## [0.6.8] - STOP and live updates survive odd server answers

- **Global STOP never raises:** a `200` answer to `POST /api/stop-all` whose robots carry an id that is not a number (`"abc"`, a list, `NaN`) or whose `robots` is not a list used to end in an unhandled exception instead of a result; the odd field is now read as 0 / ignored and the answer is shown as not clean.

- **STOP on a server without the route:** a `404` from `POST /api/stop-all` (a server that does not have the route yet) now stops every known robot one by one, like a rate limited `429` already did and like the phone and tablet apps do, instead of leaving the STOP "not confirmed".
- **Settings tree checks:** a settings read or a live `settings` / `delta` message whose controllers, robots or cameras are not objects is refused instead of replacing the state (and then breaking every panel that reads it), and a live delta over a list that holds a non-object no longer raises.
- New verifier `tests/verify_hostile_server_answers.py` (about 170 checks) covers all of the above and the wording of the refusals for 400 / 401 / 403 / 409 / 5xx with bodies that are not JSON; the WebSocket check of `verify_session_and_errors.py` now waits for the server instead of sleeping a fixed time, which failed on a loaded machine.

## [0.6.7] - Global STOP

- **STOP button on every panel:** a red **STOP** button (with the caption "Stop all", translated in the 8 languages) sits in the command deck of the classic window and in the header of the `--qtquick` shell, so it is on screen whatever panel is open. One click, no confirmation, no selected robot needed.

- **One call, every robot:** it sends `POST /api/stop-all` to every connected server and stops every robot, including those reserved by another account (a safety stop is never blocked by a reservation). `HydraConnection.stop_all()` in `net/client.py` sends it at once with a 2 s timeout, retries once when nobody answers, and when the server rate limits the call (429) stops every known robot one by one.
- **The result is shown, never assumed:** a green message when every robot stopped; a red one, kept until the next STOP, when a robot did not stop, the server could not save the stopped state, or nothing confirmed the stop (**STOP NOT CONFIRMED**, also when no server is connected). The tooltip and the status bar list each failed robot with its reason and every robot reserved by another account.

- **F12 shortcut:** the same STOP from the keyboard, application-wide, listed in **Help > Keyboard shortcuts**. It is a bare function key on purpose: it never presses a focused button (Space would) and closes nothing (Esc would).
- **Texts:** 16 new strings in the 8 language files (the button, the messages, the shortcut help).

- **Tests:** `tests/verify_stop_all.py` runs the call, the retry, the fallback, the multi-server summary, the texts, the button and the shortcut of both shells against a small local server (picked up by `tools/run_offline_verifiers.py`).

## [0.6.6] - Sessions, refusals and installers

- **No login for a scanned server:** the network scan lists the servers it finds but sends no login until the operator types a username and password, and a login the server rejects is not retried in a loop (the retries used up the server's login limit and locked the PC out for 15 minutes).

- **Session renewal:** an expired access token (403 `TOKEN_EXPIRED`) is renewed through `/api/refresh` (or a new login) and the request repeated once, for settings writes, robot commands, flashing and the admin panels; a station left open for days keeps control.
- **Clear refusals:** a command or write the server refuses now says why in the status bar: a missing permission, an expired session, an unknown command (400) or a robot reserved by another account (409); a 200 answer with warnings (a speed outside the allowed range, for one) counts as not applied and the value is rolled back. An error pushed over the WebSocket is shown and the local copy is read again.

- **Token out of the address:** the WebSocket sends the session token as the `hydra.bearer` subprotocol; a server from before that falls back to `?token=` automatically. The camera streams, saved photos and recordings, the metrics and the supervisor reads carry the bearer token, so a server that requires it for those keeps working.
- **Speed range:** the speed and acceleration sliders cover 10-500 %, the range the server applies.

- **Flashing:** the firmware version tag `1.2.0` is sent to the bootloader as 1.2 (it was sent as 1.0), the request waits up to 630 s for the server instead of giving up at 60 s, and the board record keeps the version tag instead of the file name; the mock hardware id of the first robot is 001.
- **Host temperature:** a host without a temperature sensor is shown as `-` instead of a made-up number.

- **Cameras:** switching the active server restarts the video of a camera with the same id instead of keeping the previous server's picture; a saved photo or recording that cannot be downloaded is not written to disk.
- **Installers:** the Windows installer and the `.deb` ship the `language` folder and take the version from the build (the package was named after the previous version); a program installed where it cannot write keeps its language setting in the user's config folder.

- **Window and tools:** the minimum window size is 1280x720; the ATC pickup positions keep their decimals; the log panel keeps the latest 5000 lines and shows server text as plain text; scanning ends even if one discovery source fails; a very large WebSocket message is refused instead of exhausting memory.
- **Language files:** a duplicate `LBL_BASE_PICKUP_POS` key is removed, the `&` of "Tool & Accessories" is shown, and `tests/verify_language_files.py` now checks line breaks and duplicate keys.

- **Tests:** `tests/verify_session_and_errors.py` runs the session, refusal and WebSocket behaviour against a small local server.
- The admin logs of the `--qtquick` shell have a small copy button (an icon of two sheets) that puts every line on the clipboard, so it can be pasted into a message; it turns green for a moment when it has copied.

## [0.6.5] - Portuguese interface

- **Portuguese interface:** `language/portuguese.lng` (511 keys, the same placeholders, line breaks and accelerators as English) and a `Português` entry in the Language menu. A README_por.md joins the other seven.

- **Language file check:** `tests/verify_language_files.py` (picked up by `tools/run_offline_verifiers.py`, needs no Qt) fails when a language has a missing or extra key, a changed `{placeholder}` or line break, an empty value, or when the menu and the files in `language/` disagree.

## [0.6.4] - Discovery never found a server with TLS turned on

- **Real bug, found reviewing this app for the same TLS rollout that fixed HYDRA-UMC-ANDROID-CONTROL and HYDRA-UMC-STUDIO:** `ServerInfo.base_url`/`ws_url` and `net/discovery.py`'s own probe hardcoded `http://`/`ws://`, with no way to find or reach a server that switched to HYDRA-UMC-SERVER's optional HTTPS/WSS-only mode (`TLS_CERT_PATH`/`TLS_KEY_PATH`, server.ts). `probe_host()` now tries plain HTTP first (today's default, unchanged for every server that hasn't opted in) and, only if that gets no answer at all, retries once over HTTPS - remembered on the returned `ServerInfo` (`use_tls`) for every later call `net/client.py` already makes through `base_url`/`ws_url`, which needed no changes at all. 3 new checks in `tests/verify_discovery.py`. Manually adding a server by address still assumes plain HTTP, unchanged - only automatic discovery gained the fallback.

## [0.6.3] - Motion source in the overview

- The robot overview (classic and Qt Quick shells) now says whether each robot is offline, simulated (online without a connected tool controller, so the machine does not move) or live, in all seven languages, following the same rule as STUDIO.

## [0.6.2] - A saved per-part color now reaches the live 3D viewport, not just HYDRA-UMC-EDITOR-STL's own preview

The separate HYDRA-UMC-EDITOR-STL tool already saved a real per-part
color annotation (`part_colors.json`, one sidecar per model folder) next
to a model's own STL parts, but nothing here ever read it back. A new
`render/part_colors.py` loads that same sidecar; `viewport.py`'s own
`RobotGLRenderer` (shared by both the classic `RobotViewport` and the
QtQuick shell's `OffscreenRobotRenderer` - one real render path, both
fixed at once) and `module_rig.py`'s heated-bed/vacuum-table/rack
segment builders now use a saved color per part when one exists, never
inventing one when the sidecar simply doesn't exist yet.

## [0.6.1] - Qt Quick shell: Camera Media panel and snapshot/recording controls

The `--qtquick` shell had no way at all to take a snapshot, start/stop a
recording, or browse/play back/delete a saved one - only the default
Widgets UI had this. Closed the gap in one pass: `SuiteQtBridge` gained
real snapshot/recording Slots on each camera card (reusing the same
`net/client.py` methods the Widgets panel already calls), plus a full
Camera Media panel (filter by camera, browse saved snapshots/recordings,
play back a recording frame-by-frame at its real recorded rate, delete)
backed by a new `MediaFrameProvider` and the same real MJPEG frame-marker
parser the Widgets panel already uses - never a second, independent copy
of that parsing logic.

- Build version synchronized with `hydra-umc.project.json` and the repository-native version source.

## [0.6.0] - New Camera Media panel: browse, play back and delete saved snapshots/recordings

Real parity gap closed: CamerasPanel could start/stop a recording, but
SUITE had no way at all to browse, play back, or delete what actually
got saved - matching HYDRA-UMC-STUDIO's own new CameraMediaView.tsx/
MjpegRecordingPlayer.tsx feature set.

- New `camera_media_panel.py` (`CameraMediaPanel`) - lists every real
  saved snapshot/recording (`GET /api/camera/media`), filterable per
  camera, with a real viewer: a snapshot shows as a real `QPixmap`; a
  recording steps through its own real JPEG frames
  (`parse_mjpeg_frames()`, the same real SOI/EOI marker-scan
  `cameras_panel.py`'s own `iter_mjpeg_frames()` already uses for a live
  stream, applied here to an already-downloaded static blob) under a
  real `QTimer`, with Play/Pause/Stop and a real seek slider. Uses the
  server's own real per-recording `durationMs`/`frameCount` for an
  honest per-frame interval when present, falling back to a fixed step
  for an older recording saved before that metadata existed - never an
  invented frame rate.
- `net/client.py`: new `fetch_camera_media_bytes()` (deliberately
  unauthenticated, matching the server's own open route - the same
  reasoning STUDIO's own README already documents) and
  `delete_camera_media()` (real, permanent, admin-only `DELETE`).
- Save As (writes the real fetched bytes to a local file) and Delete
  (with a real confirmation prompt) round-trip to the live server.
- New "Camera Media" nav entry/dock, tabbed next to Cameras. 8 new
  regression assertions in `tests/verify_camera_media_panel.py`.

## [0.5.9] - New Robots Catalog panel, with a real per-model activate/deactivate switch

- New `robot_catalog.py` - the same 24-model manufacturer/DOF metadata as
  HYDRA-UMC-STUDIO's own store.tsx `ROBOT_MANUFACTURERS` (kept in sync by
  hand; asserted against `render/kinematics.py`'s real `ROBOT_REGISTRY`
  in `tests/verify_robots_catalog_panel.py` so the two can't silently
  drift). New **Robots Catalog** dock (first item under Industrial,
  matching STUDIO's own menu order) - `RobotsCatalogPanel` lists every
  real model, filterable by manufacturer/DOF, with a standalone
  `RobotViewport` preview on the left (the same real QOpenGLWidget the
  main 3D Viewport dock already uses) and a per-model checkbox writing
  the same real `settings.enabledRobotModels` field STUDIO's own
  RobotsCatalogView.tsx writes (`HydraState.is_robot_model_enabled()`/
  `set_robot_model_enabled()` - the one shared settings tree both apps
  read/write over `GET`/`POST /api/settings`).

## [0.5.8] - About dialog shows the active server's own version too

- The About dialog only ever showed this app's own `__version__` -
  matching HYDRA-UMC-STUDIO's own About.tsx fix, it now also fetches and
  shows the active connection's real `GET /api/hydra-info` `appVersion`
  (`AboutDialog` gained a `server_version` parameter; `_show_about` is
  now async to fetch it fresh on every open, since the active connection
  can change between opens). Shows "N/A" with no active connection or on
  a failed fetch - never a stale or fabricated value. `ABOUT_VERSION`
  split into `ABOUT_VERSION_SUITE`/`ABOUT_VERSION_SERVER` across all 7
  `.lng` files.

## [0.5.7] - Real camera snapshot/recording capture, matching STUDIO

- `pnp_rig.py`'s own standalone `PNP_MESH_DIR` constant (separate from
  `MACHINE_MESH_DIRS`, used only by `tests/verify_pnp_static_parts.py`)
  was missed in 0.5.6's model-library reorganization - still pointed at
  the pre-reorg bare `lumenpnp`, breaking that one verifier. Fixed to
  `machine-pnp/lumenpnp`, matching `MACHINE_MESH_DIRS["lumenPnP"]`.
- The Cameras panel had no snapshot/recording capture at all - only a
  live MJPEG preview. New `HydraConnection.take_camera_snapshot()`/
  `start_camera_recording()`/`stop_camera_recording()`/
  `list_camera_media()` (net/client.py), matching `send_ptz()`'s own
  pattern, call HYDRA-UMC-SERVER's new camera media endpoints (see that
  repo's own CHANGELOG). Each camera card now has a real Take
  Photo button and a Start/Stop Recording toggle; a freshly-created card
  syncs its own recording indicator from the server's real
  `GET /api/camera/media` once (not every state broadcast) instead of
  always assuming "not recording", the same real-state-over-local-guess
  fix HYDRA-UMC-STUDIO's own CameraMediaView.tsx applies. New
  `BTN_CAMERA_SNAPSHOT`/`BTN_CAMERA_RECORD_START`/
  `BTN_CAMERA_RECORD_STOP`/`MSG_CAMERA_SNAPSHOT_FAILED`/
  `MSG_CAMERA_RECORDING_FAILED` keys across all 7 `.lng` files.
  `tests/verify_cameras_panel.py` covers the real capture-call
  forwarding, a failed start reverting the toggle, and a fresh card
  picking up real server-side recording state.

## [0.5.6] - Model library reorganized into category folders

- `assets/meshes/` was one flat folder mixing 24 robot arms, 4 independent
  PnP/CNC/laser machine copies, heated beds, racks and vacuum tables. Split
  into `robots-5-dof/`, `robots-6-dof/` (plus a reserved, currently-empty
  `robots-7-dof/` - no 7-DOF model exists in `kinematics.py`'s own
  `ROBOT_REGISTRY` yet), `machine-pnp/{lumenpnp,juanenpnp}/`,
  `machine-cnc/juanencnc/`, `machine-laser/juanenlaser/`, and
  `heatedbeds/default/`, `racks/default/`, `vacuum-tables/default/` (a
  `default/` variant subfolder under each, room for future alternates
  without another reshuffle), matching HYDRA-UMC-STUDIO's own
  identical reorganization. DOF classification per robot comes straight
  from `ROBOT_REGISTRY`'s own model-name strings (e.g. `(5-DOF)`), not
  guessed from STL file/joint counts. `kinematics.py`'s `mesh_dir` per
  robot, `pnp_rig.py`'s `MACHINE_MESH_DIRS`, and `heated_beds.py`/
  `racks.py`/`vacuum_tables.py`'s catalog directory constants were all
  updated to the new paths - `viewport.py`'s own mesh loading needed no
  code change, since it already just joins `ASSETS_DIR` with whatever
  string `mesh_dir` holds. Verified every registered robot/machine's
  mesh directory and files resolve on disk, plus a full re-run of the
  kinematics/heated-bed/rack/vacuum-table/pick-and-place verifiers.
  Added a `metadata.json` (id/model/manufacturer/dof/category, or
  id/name/manufacturer/category for machines) next to each model folder
  alongside its existing `ATTRIBUTION.txt`.

## [0.5.5] - trajectory_panel.py now reads/writes HYDRA-UMC STUDIO's own real WORKS/*.json format

Closes the gap this repo's own README/ROADMAP.md previously disclosed honestly: `trajectory_panel.py` was a
local-only point recorder with no connection at all to HYDRA-UMC STUDIO's own `WORKS/*.json` trajectory files.

Added `HydraConnection.save_work_file()`/`fetch_works_index()`/`fetch_work_file()` (`hydra_suite/net/client.py`) -
the same `POST /api/upload-work` and `GET /<folder>/index.json`/`GET /<folder>/<file>.json` calls
HYDRA-UMC-STUDIO's own `RobotDetail.tsx` already makes. `trajectory_panel.py` gained two new buttons: "Export to
Works..." writes the currently recorded points as a real `<folder>/<name>.json` Work file (stripping this panel's
own local `_time` display column - the points are already in the format's native-joints shape, `j1..j6`, so no
Cartesian conversion is needed), and "Import from Works..." lists that robot's real Work files and loads one back
into the table, skipping any point that is Cartesian-only (no joint values) since this panel has no inverse-
kinematics engine to jog back to one. The target folder resolves the same way STUDIO's own RobotDetail.tsx does:
`settings.worksPaths[robot.id]` if configured, else `WORKS/<robot name, whitespace stripped>` - so a point
recorded in either app lands in, and can be played back from, the same real folder. New i18n keys added across
all 7 language files. `tools/run_offline_verifiers.py`'s existing 28 scripts all still pass unmodified.

## [0.5.4] - N01: real System Supervisor panel, closing the last real STUDIO parity gap

New `SystemSupervisorPanel` (`ui/panels/system_supervisor_panel.py`) - the
desktop counterpart to HYDRA-UMC-STUDIO's own `SystemSupervisor.tsx`, the
one panel from the original 11-panel parity backlog that was never
actually ported. Polls the real, already-existing `GET
/api/system/supervisor` (no auth required server-side) every 2s, keeping
its own rolling client-side history window (same 60-sample/2s convention
STUDIO's own component uses, since the server itself keeps no history):
CPU/memory/disk/temperature/load-average stat tiles, a CPU trend chart,
per-core load bars with live clock speed, memory and temperature trend
charts (via `PySide6.QtCharts`, already proven working elsewhere in this
app's QWidgets stack), a network throughput chart (rx/tx delta rate per
interface, only when the host actually has real traffic counters to
read), and a top-processes table. Every field renders its own honest
"-"/"N/A" when this host genuinely can't supply it (a non-Linux dev
machine, a kernel without cpufreq exposed, `ps`/`df` missing), never a
placeholder number - matching STUDIO's own convention exactly.

New `HydraConnection.fetch_system_supervisor()` - a plain on-demand fetch
(like `fetch_admin_clients()`/`fetch_telemetry_query()`), deliberately
NOT folded into the continuous `_metrics_loop()` background poll
`/api/system/metrics` already uses: this heavier route runs a real
`ps`/`df` on the host every call, so it should only run while this panel
is actually the one asking.

Wired into the real dock/nav system (`main_window.py`, `nav_sidebar.py`)
next to the other Ecosystem/Admin panels - no `conn.is_admin` gate,
since the real route itself needs no auth (an invented gate would be a
permission requirement that doesn't actually exist, same reasoning
`nav_sidebar.py`'s own header comment already gives for every other
ecosystem-wide panel in this app). 30 new translation keys added to all
7 `language/*.lng` files (verified in sync - 473 keys each). Verified for
real: full `tools/build_test.py` (95-file compile + all 28
`tests/verify_*.py` offline verifiers, `verify_nav_sidebar.py` included -
constructs the real `MainWindow`, so a wiring mistake in either the dock
or the nav sidebar would fail it the same way it would fail a person
clicking through the app by hand).

## [0.5.3] - XY-table axis/unit labels were hardcoded English, never routed through the language files

- The XY Table panel's own "X Axis"/"Y Axis" labels and the rack's own
  "Table X (mm)"/"Table Y (mm)" labels were plain literal QML strings -
  every other language always showed English text there regardless of
  the selected language, since `suiteBackend.uiText()` was never called
  for them. New `QT_XY_TABLE_X_AXIS`/`QT_XY_TABLE_Y_AXIS`/
  `QT_XY_TABLE_LABEL` keys added to all 7 `language/*.lng` files, wired
  into `assets/qml/Main.qml`.
- Verified the 3 new keys load correctly from all 7 real `.lng` files
  (`hydra_suite.i18n.load_language()`), and `tools/build_test.py`'s
  offline verifier suite (28/28, including `verify_xy_table_panel.py`)
  still passes unchanged.

## [0.5.2] - Throttle robot-id collision, delta/settings convergence

- `net/client.py`'s per-command throttle (`_throttle_tasks`/
  `_throttle_latest_send`) was keyed by command name alone - two different
  robots sending the SAME command name (e.g. both jogging) in the same
  throttle window shared one slot, so one robot's pending send could
  silently overwrite the other's before either reached the network. Keyed
  by `(robot_id, command)` instead. `stop`/`play`/`pause` already sent
  immediately (`debounce_ms=0`, a different command name besides) and were
  never affected.
- `_apply_robot_delta()` mutates local state from a real targeted
  delta but never updated `_last_payload_json` (the echo-guard baseline
  that suppresses our own writes echoed back) - a later full snapshot
  whose payload happened to be byte-identical to the one from BEFORE that
  delta (the delta's own change getting reverted/superseded server-side)
  then matched the stale baseline and was wrongly dropped as "our own
  echo", permanently stranding local state on the post-delta value.
  Recomputed from the mutated state so a later snapshot is compared
  against what's actually true right now, not what was true before the
  delta.
- Add `tests/verify_delta_settings_convergence.py` and extend
  `tests/verify_send_command_debounce.py` with real regression coverage
  for both (each confirmed to fail without its own fix, and pass with it).

Live report: running the documented `build-test.bat` produced a wall of
`ModuleNotFoundError` (numpy/PySide6/httpx/qasync) across all 27 offline
verifiers, looking exactly like the project was broken. Root cause:
unlike `run.sh`/`run.bat`/`build_exe.sh`/`build_exe.bat` (which all
correctly activate `.venv` first), `build-test.sh`/`build-test.bat`
called the bare `python3`/`python`/`py -3` launcher directly - on any
machine following the normal, correct workflow (`build_exe` creates
`.venv` and installs `requirements.txt` into it, nothing is installed
globally), this reliably fails every dependency-requiring verifier.
Fixed to activate `.venv` first, exactly like the other 4 scripts
already do. Tooling-only fix (dev scripts, not shipped application
code) - no version bump, matching this repo's own convention for
non-runtime changes.

## [0.5.1] - Table model configuration: heated beds, racks, vacuum tables, CAD module STL

- Separate JuanenPnP, JuanenCNC and JuanenLaser into independent editable STL
  directories (167 meshes each), retaining the untouched LumenPnP source and
  attribution. Replace CNC/laser primitive previews with the copied CAD assembly.
- Load variant STL directly, isolate caches by machine and document CAD-size
  behavior, editing/reloading and retained module settings in seven languages.
- Frame each machine from its mesh bounds and cover machine selection in the
  classic/Qt Quick previews, plus the 27-script offline verification suite.

- Add configurable rack width/depth (1 mm steps), capacity-driven STL guides
  and independent color metadata. Preserve pickup poses and the other rack.
  Ship editable OpenSCAD/components/default assembly, seven-language controls
  and documentation, geometry regression tests and live rack previews.

- Add four detailed heated-bed STL presets and their parametric OpenSCAD source,
  all 5 mm high. Classic and Qt Quick controls support preset selection and
  5 mm footprint edits without changing heater state; default/reset is 200x200.
- Reuse the STL preview for both table types, add heated-bed verification and
  document the assets/settings contract in the guide and all seven README/UI languages.

- Allow vacuum-table footprint edits in 5 mm steps, preserving thickness,
  controls and placement. Share explicit customSize settings with STUDIO/SERVER.
- Put the Qt Quick model selector in the vacuum panel; preview cache now
  includes dimensions. Update the seven UI languages, README and model guide.

- Keep the Qt Quick shell verifier offline, including background HTTP polls;
  drive UI events through qasync and bound cancellation before closing its loop.
- Correct the vacuum-table guide to invoke the current verifier script instead
  of the removed unittest filename. No model geometry or version is changed.

## [0.5.0]

- Build version synchronized with `hydra-umc.project.json` and the repository-native version source.

## [0.4.9] - Real selectable vacuum table models replace the primitive one

- Ports HYDRA-UMC-STUDIO's vacuum-table catalog to this app: six real
  vacuum tables (`assets/meshes/vacuum-tables/`), each with its OpenSCAD
  source and a binary STL - byte-for-byte the same asset set STUDIO ships,
  same `catalog.json`, same `modelId` values in robot settings.
- Model selectors in both the classic and Qt Quick vacuum-table panels;
  the selected STL renders in each panel's own embedded preview. Selecting a
  model keeps pump/valve state and placement intact - only geometry and the
  fixed physical dimensions change (`select_vacuum_table()` in
  `hydra_suite/vacuum_tables.py`). Reset/enable use the 160x120 mm catalog
  default and switch pump and valve off.
- Seven-language selector/help/error strings, README updates,
  `docs/VACUUM_TABLE_MODELS.md`. `tests/verify_vacuum_tables.py` (new,
  discovered by `run_offline_verifiers.py`) validates every STL's real
  triangle count and byte length, the world-metre bounding box against each
  catalog entry, and the whitelist-and-preserve contract of
  `select_vacuum_table()`/`vacuum_table_model()`; `verify_module_config_panel.py`
  gains the panel-level six-model selection / state-preservation / reset checks.

## [0.4.8] - LumenPnP: 160 real parts wired into pnp_rig.py/viewport.py + A07 dist/ CHANGELOG fix

- **LumenPnP fully wired**: `render/pnp_rig.py` and `render/viewport.py`
  now load and render all 160 real static CAD parts (legs, control box,
  frame extrusions, cameras/lights, feeders, motors, pulleys, belts, the
  real drag chains, and more) alongside the 7 kinematic links - mirrors
  HYDRA-UMC-STUDIO's own `LumenPnPRig.tsx` batches 1-5. Each part is
  attached to whichever of `base`/`y_carriage`/`x_carriage` matches its
  own real mechanical role and drawn with that link's own real transform
  and color. Closes the "SUITE has the data but `pnp_rig.py` never loads
  it" gap those STUDIO commits explicitly flagged as open. New
  `tests/verify_pnp_static_parts.py`: real part-list/owner consistency
  checks plus a real load of all 167 meshes (no GL context needed).
- **A07**: `build_exe.sh`/`build_exe.bat` now also copy `CHANGELOG.md`
  into `dist/` alongside `README.md` - the canonical README's own
  `[CHANGELOG.md](CHANGELOG.md)` link was correct in the repo, but
  `dist/` never carried the file it points to, a dangling link in the
  distributed copy only.

Verified: `tools/build_test.py` (23 offline verifiers incl. the new one
+ Python compile), `tools/ci_validate.py` PASS.

## [0.4.7] - LumenPnP: 26 more real parts as data (160 total)

Mirrors STUDIO's own batch 5: nozzle-rotation motors, a 2nd
blade-dispenser pair, a 2nd pump/valve pair, spare nozzle tips, the
real X-axis drag chain, a 3rd Z-rail carriage, generic frame hardware
(`assets/meshes/lumenpnp/parts/`). 160 real parts total now. Also
carries the `nozzle-camera-mask_001` bucketing fix from STUDIO's own
manifest (base_link -> x_carriage). `render/pnp_rig.py` still does not
load any of the 160 (unchanged open item, see the 0.4.5 entry below).

## [0.4.6] - LumenPnP: ground-offset fix + 87 more real parts as data + Pick & Place resizable split

- **Ground-offset fix**: `render/pnp_rig.py`'s `PNP_ROOT` now composes a
  `GROUND_OFFSET_M` lift, ported from the same real fix in
  HYDRA-UMC-STUDIO's `LumenPnPRig.tsx` - the real legs (once wired into
  this app's own mesh set, see the 0.4.5 entry below) reach Z=-100.81mm,
  below CAD Z=0 (the machine's own work surface, not its feet). Applied
  ahead of that wiring so the offset is already correct the day it
  lands, rather than reintroducing the same "half the machine hidden
  below the floor" bug found live on STUDIO.
- **87 more real CAD parts as data** (`assets/meshes/lumenpnp/parts/`,
  mirroring STUDIO's own batches 2-4 - motors/pulleys/idlers/the real
  30-link Y drag chain, GT2 belts/tension-arms/belt-clamps, rails/
  carriages/staging plates/fiducial board/blade mechanisms/cable clips)
  - 134 total now. `render/pnp_rig.py` still does not load any of them
  (unchanged from 0.4.5 - real open work, not silently dropped).
- **Pick & Place panel resizable split**: `pick_and_place_panel.py`'s
  Module Settings + 3D viewer now sit in a `QSplitter` (default 40/60,
  same ratio as STUDIO's own PickAndPlace.tsx) instead of a fixed
  1:1 `QHBoxLayout` - this toolkit's own native drag-handle widget, no
  hand-rolled pointer-drag math needed like the web side.

## [0.4.5] - LumenPnP: 47 real CAD parts added as data (legs, control box, frame, cameras, feeders, gantry hardware)

Adds `assets/meshes/lumenpnp/parts/*.stl` (47 individually-exported real
CAD parts, ~6.6MB combined - the machine's own 4 legs, control box+lid,
7 frame extrusion segments, both cameras+ring lights+light mounts, all 6
strip-feeder sizes, the vacuum pump, a solenoid valve, the nozzle rack,
2 nozzle holders and the X/Y gantry brackets), mirroring HYDRA-UMC
STUDIO's own `LumenPnPRig.tsx` expansion - same real source
(`assembly.FCStd`), same per-part selection and link assignment, see
`assets/meshes/lumenpnp/ATTRIBUTION.txt` and `parts/manifest.json` for
the full methodology. **`render/pnp_rig.py` is NOT yet wired to load
these** - this commit ships the data only, so a future session can add
them to the render/viewport pipeline without re-running the CAD export.
Tracked as open work, not a finished parity item.

## [0.4.4] - LumenPnP/JuanenPnP: nozzle no longer spins its own housing

`render/pnp_rig.py` merged each Z-carriage housing and its nozzle into
one rigid transform per side (`z_carriage_n1`/`z_carriage_n2`) that
translated *and* rotated together. Real, visible bug ported from the
same fix in HYDRA-UMC-STUDIO's `LumenPnPRig.tsx`: the housing's own real
footprint at that joint is ~44x51mm (measured off the real per-part CAD
bounding box), so `pnp_world_link_transforms()` rotated the whole
rectangular slider block around Z along with the nozzle, which the
physical machine never does. Split into `z_carriage_left`/
`z_carriage_right` (translate only) + `nozzle_left`/`nozzle_right`
(rotate only, same joint origin as their carriage parent) - matching
this ecosystem's own formal `lumenpnp_juanenpnp.urdf` link-for-link.
`render/viewport.py`'s per-link colors and `tests/verify_pick_and_place_
panel.py`'s real kinematics assertions updated to match; new mesh files
under `assets/meshes/lumenpnp/` (see that folder's own ATTRIBUTION.txt).

## [0.4.3]

- Docs-only: `docs/ROADMAP.md`'s own atomic-sync entry updated with a real
  clarification from the owner - the robot's own 2 generic valves/pumps
  (`RobotView.valves`/`.pumps`) and a tool-attachment module's own
  `pumpActive`/`valveActive` (e.g. VacuumTablePanel's) really are two
  separate physical concepts, not a naming accident: a robot's own head/
  tool can need one or several valves/pumps depending on which real tool
  is attached, and a robot's own table can independently carry something
  that needs one too (e.g. a vacuum table on top of the XY table). Fixed
  at exactly 2 is itself a known, un-redesigned simplification - noted
  honestly rather than silently assumed correct.

## [0.4.2]

- **Atomic per-command sync extended to play/pause/stop/tool/valve/pump**
  (`robot_control.py`) - these now send the same atomic
  `POST /api/robot/:id/command` the joint knob and speed/acceleration
  sliders already used, instead of never being wired at all (this app
  had no UI for them before). Matches HYDRA-UMC-ANDROID-CONTROL's own
  atomic commands and HYDRA-UMC-STUDIO's own RobotDetail.tsx transport
  buttons/I/O tab exactly: Play is disabled with nothing real in the
  robot's own server-synced `recordedPoints` to replay (this app's own
  `trajectory_panel.py` is a separate, local-only point list that never
  reaches that field); "valve"/"pump" are the robot's own 2 generic ones
  (`RobotView.valves`/`.pumps`), a genuinely distinct field from a
  tool-attachment module's own `pumpActive`/`valveActive` (e.g.
  VacuumTablePanel's), which still writes via `push_active_state()` and
  is unrelated to this change. New `tests/verify_robot_control_panel.py`
  (a real `HydraConnection` with `httpx.AsyncClient.post` monkeypatched)
  asserts the exact command name and params each control sends. See
  `docs/ROADMAP.md`'s own "Atomic per-command sync" entry, moved from
  "deliberately out of scope" now that this is real.
- **Found while re-checking the code: neither
  `tools/build_test.py` nor `.github/workflows/ci.yml` ever ran the real
  Qt/backend control verifiers under `tests/verify_*.py` - both only
  ever compiled Python sources.** A broken button connection, a control
  that stopped reflecting real state, or a panel that crashed on
  construction could reach `main` with a fully green CI. New
  `tools/run_offline_verifiers.py` discovers and runs every
  `tests/verify_*.py` script under a headless Qt platform
  (`QT_QPA_PLATFORM=offscreen`), deliberately never
  `tests/test_net_manual.py` (needs a real, already-running
  HYDRA-UMC-SERVER, excluded by the glob itself). Wired into both
  `tools/build_test.py` (local, `is_file()`-gated so it stays a no-op
  for any other repo reusing that same generic script) and this
  repository's own CI workflow (new `pip install -r requirements.txt` +
  a small `apt-get` step for PySide6's offscreen platform runtime
  libraries, both gated on the runner script's own existence).
  **Two real, pre-existing bugs surfaced immediately by actually running
  all 21 scripts back to back for the first time, both fixed here too:**
  `verify_cameras_panel.py` reliably crashed the interpreter on exit
  (`STATUS_STACK_BUFFER_OVERRUN` on Windows) because `CamerasPanel`
  starts a real, unconditional 3s `QTimer` at construction that this
  script never stopped, alongside its own never-closed
  `qasync.QEventLoop` - both are now cleaned up explicitly before the
  script exits. `verify_flasher_panel.py` had a real, if rare
  (empirically ~1 in 5-10 runs), source of a spurious failure: its own
  end-to-end mock-flash assertion didn't set `allow_downgrade=True`
  first, leaving `can_ota.py`'s own deliberate ~3% unseeded
  anti-rollback simulation free to trigger - `verify_can_ota.py` already
  avoided that same branch the same way; this just applies that
  existing convention here too. Sanity-checked live: a deliberately
  broken real assertion (a wrong reset-default constant) was confirmed
  to fail both the individual script and the batch runner, then
  reverted. All 21 scripts now pass reliably, repeatedly, in a real
  local run of `tools/build_test.py`.
- **Fixed real overlapping-text layout bugs in the `--qtquick` deck.**
  Found from a direct user report of wide elements sitting on top of
  other controls, hiding their functions. Root cause, confirmed with a
  real on-screen check (not a theory): a `RowLayout` doesn't reserve
  real height for a wrapped `Text` sibling sharing its row with another
  control - the row sizes itself off that Text's un-wrapped single-line
  height, and the wrapped second line spills down over whatever comes
  next. Hit twice here: the Ecosystem Services panel's own service-name
  card header (several real service names, e.g.
  `HYDRA-UMC-VISUAL-SERVOING-API`, genuinely wrap at that card's fixed
  width, spilling over the health badge/description below), and the
  Tester panel's own Self-Test note (spilling over the Raw Bus Monitor
  section below it). Fixed both by binding the row's own
  `Layout.preferredHeight` to `Math.max()` of its real children's
  `implicitHeight`. Separately, the 3D Viewport panel's own
  "unavailable" message used `anchors.centerIn` plus an arithmetic
  `width: parent.width - 40` that could freeze at whatever width its
  parent had at component-completion and never re-evaluate afterward,
  wrapping the message one word per line in a sliver a few pixels wide
  (confirmed on a structurally identical case in
  HYDRA-UMC-EDITOR-URDF's own viewport panel) - switched to
  `anchors.fill` + margins, which doesn't have that failure mode.
- **Real Qt Quick command-deck shell, the "redesign from zero" this
  project needed** after both real ways of embedding QML inside the
  established `QMainWindow`+`QDockWidget` tree proved unsafe:
  `QQuickWidget` painted solid black; `QQuickView`+`createWindowContainer`
  rendered correctly in isolation but corrupted sibling widgets' real
  Z-order inside this app's actual 26-dock layout (NavSidebar vanished,
  panels visually overlapped - reverted before shipping). New
  `qt_suite.py`/`assets/qml/Main.qml` are a STANDALONE pure-QML
  `ApplicationWindow` instead - the same real shape as
  HYDRA-UMC-OS-REBUILDER/HYDRA-UMC-UPDATER/URTC-TESTER/URTC-FLASHER
  (all of which already render correctly), not an embed, so the mixing
  problem those two failed attempts hit doesn't apply here.
  `hydra_suite.app.SuiteController` is reused completely unchanged - it
  was already a plain, toolkit-agnostic `QObject` with Qt Signals.
  Navigation trades `QDockWidget`'s float/split/tab-merge flexibility
  for HYDRA-UMC-STUDIO's own simpler nav-sidebar-plus-single-content-
  pane shape (the real taxonomy - `ROOT_ITEMS`/`INDUSTRIAL_ITEMS`/
  `URTC_ITEMS`/`HYDRAUMC_ITEMS`/`HYDRAUMC_ECOSYSTEM_ITEMS` - is
  transcribed from `nav_sidebar.py`'s own real source of truth, not a
  third invented one), a deliberate real design choice per the
  STUDIO<->SUITE parity rule. Run `python main.py --qtquick` to see
  this shell - the classic, fully-functional `QDockWidget` app remains
  the default entry point, same opt-in convention URTC-TESTER/
  URTC-FLASHER used while THEY were mid-migration. New
  `verify_qt_suite_shell.py` (real nav-taxonomy parity check against
  `nav_sidebar.py`'s own `ALL_DOCK_KEYS`, real per-panel assertions
  against the real backend objects, zero-QML-warnings load check).

  **Real, honest status** - 11 of the 26 real panels are ported to
  actual QML content so far; every other one shows a real "not yet
  migrated" placeholder (a small amber dot next to its nav label)
  rather than a fake, empty-but-styled panel pretending to be done:
  - **Servers** - the swarm's real entry point: network scan, manual
    add, per-row status/active/credentials/remove.
  - **Overview** - Active Controller/System Metrics cards + robot
    table, from real `SuiteController` signals.
  - **Logs** - this app's own local Python log, real level/text
    filtering.
  - **Robot Control** - real per-joint jog sliders and speed/
    acceleration, routed through the exact same atomic, debounced
    `send_robot_command()`/optimistic-update path the classic panel
    uses. `RotaryKnob`'s own custom dial isn't reproduced - a `Slider`
    alone already sets the identical real value.
  - **Trajectory** - the same real local-only point recorder as the
    classic panel (record/jog-to-point/delete); points reset only when
    the selected robot itself changes.
  - **AI Family Status** - the real `GET /api/ecosystem/status` scan
    filtered to the 2 real AI families, cross-referenced against the
    same server-persisted `settings.aiHailo` field STUDIO's own Config
    tab writes, warning when a family has live projects but no Hailo
    device configured.
  - **Admin Clients** ("Connected Apps") - every live WebSocket
    connection to the active server right now, admin-first sort, a
    live "Xm ago" duration ticking every second independent of the 5s
    data poll, exactly matching the classic panel's own two-timer
    design.
  - **Admin Logs** ("Server Log") - the remote Server's own on-disk
    log, real tag extraction/filtering, and the same real "clear the
    screen, keep tailing" anchor trick as the classic panel.
  - **Admin Server** ("Server Configuration") - listen-port config (a
    save never rebinds the live socket, same real note as the classic
    panel), a live `GET /api/hydra-info` snapshot, and a graceful
    restart behind a new shared confirm dialog every future destructive
    action in this shell can reuse.
  - **Ecosystem Services** - the same real `GET /api/ecosystem/status`
    scan AI Family Status uses, grouped into a real card grid by family
    with the same 5-state health color/badge logic and admin-only
    Start/Stop/Restart per card (Stop/Restart behind the shared confirm
    dialog).
  - **Ecosystem Telemetry** - the same real two modes
    HYDRA-UMC-DATALAKE's own API exposes (raw points via
    `GET /api/telemetry/query`, bucketed via `/aggregate`), quick
    time-range presets, and a min/max/avg/count stat row. Chart
    rendering is a hand-drawn QML `Canvas` (a real polyline for raw
    points, real bars for aggregated buckets) rather than
    `import QtCharts` in QML - that module segfaults on load in this
    real environment (PySide6 6.11.1, confirmed both offscreen and
    on-screen - a real crash, not a test artifact).
  - **XY Table** - the same real, deliberately-preserved
    `hasXYTable`/`xyTable` quirk the classic panel already documents:
    Enable sets only the flag (the settings page shows with a 500mm
    display fallback, but the real config object doesn't exist yet, so
    width/jog are genuine no-ops) until Reset actually creates one
    (writing 300mm - a real, different number from the display
    fallback). Own independent robot selection, not shared with Robot
    Control/Trajectory, matching the classic panel's own separate
    combo box. The right-hand "3D Live View" isn't ported, same real,
    separate omission as every panel in this family.
  - **Rack Manager** - the same real, deliberately-preserved quirk the
    classic panel's own header documents: Reset resets BOTH rack1 and
    rack2 back to their real seed defaults (rack1=Input, rack2=Output)
    regardless of which rack's own Reset button was clicked, discarding
    any local changes to either. A real decimal-capable `SpinBox`
    (QML's own is integer-only by default) for the 2-decimal joint/
    table position fields.
  - **Pick and Place** - the Machine combo (JuanenPnP/LumenPnP), real
    Enable/Remove/Reset, and the 5 pose-preview sliders (X/Y/Z axis,
    both nozzle rotations) bound to the classic panel's own real fixed
    hardware bounds (433mm/487mm/90mm travel, ±180° nozzle) - each
    machine type keeps its own independent module block, exactly like
    the classic panel's real per-`machineType` state. Manual pose
    preview only, same real scope as the classic panel (neither PnP
    machine has a live firmware feed yet). The right-hand "3D Live
    View" isn't ported, same real, separate omission as every panel in
    this family. **Real bug caught by this panel's own on-screen
    screenshot before shipping**: the axis `SpinBox`es' numeric field
    was too narrow (90px) to fit the real fixed-bound values -
    "250"/"-90" rendered as just their last digit while the paired
    `Slider` sat at the correct position the whole time. Widened to
    150px.
  - **Kinematic Brain Stage** - UNLIKE every panel above, this is
    CONTROLLER-level state (one Kinematic Brain per controller), so it
    has no robot selector at all, matching the classic panel's own
    header note. XY gantry jog (X/Y1/Y2/Z, real step presets, real
    per-axis bound clamping) + table size, heated bed (thermistor
    readouts, target temp, SSR toggle), ATC revolver (prev/next, tool
    count, homed indicator, real negative-index-wraparound handling),
    conveyor (install-then-run/speed, hidden until installed, matching
    the classic panel's own real "not installed yet" state), a
    12-button Endstops grid, and 3 checkable toggle-button grids (Fans/
    Pumps/Valves) via one new reusable `ToggleGrid` QML component
    instead of hand-rolling the grid 3 times.
  - **CNC, Laser, Heated Bed and Vacuum Table** - all 4 real nav keys
    share ONE generic bridge implementation and QML `Component`,
    mirroring `module_config_panel.py`'s own `ModuleConfigPanel(module_key,
    heading_key, machine_name)` parameterization exactly (robot
    selector, enable/disable, width/length, reset) instead of 4
    near-duplicate ports - each nav key still keeps its own real,
    independent robot selection. Heated Bed's and Vacuum Table's own
    real "extra" shapes (SSR toggle/target temp/thermistor readouts;
    pump/valve toggles) are gated by a real `moduleExtraKind` property
    rather than 4 separate QML files. Reproduces Vacuum Table's own
    real, if minor, inconsistency faithfully: it DISPLAYS the same
    500mm fallback as the other 3 modules before anything is written,
    but its own Reset writes 100mm - a genuine mismatch already present
    in HYDRA-UMC-STUDIO's own source, not invented here. The right-hand
    "3D Live View" isn't ported for any of the 4, same real, separate
    omission as every panel in this family.
  - **ATC Tools Configuration** - a genuinely fresh, purpose-built port
    (NOT built on the generic Module Config shape above - `RobotView.atc`
    is `None` when unconfigured with no separate `enabled` flag, unlike
    every other tool attachment): all 3 real layout modes (vertical/
    horizontal panel, revolver), the 25-item real URTC tool catalog per
    slot, a real 6-joint (+ table tx/ty when this robot has one) position
    editor per panel slot and for the revolver's own base pickup
    position, real JSON export/import with the same validation the
    classic panel's own `QMessageBox.warning()` does (round-tripped
    end-to-end against a real temp file in `verify_qt_suite_shell.py`,
    not just in-memory state), and the real 2D graphic representation
    (grid of slots, or a circular revolver) as a hand-drawn QML `Canvas`
    - genuinely ported this time, not the family's usual 3D-viewport
    omission, since the classic panel's own graphic is from-scratch
    QPainter/CSS on both sides already, not a 3D dependency. **Real bug
    caught by this panel's own on-screen screenshot before shipping**:
    the position-editor `SpinBox`es repeated the exact same too-narrow
    (90px) mistake Pick and Place already found and fixed - a real value
    of 45 rendered as "5". Widened to 150px; confirmed fixed with a
    second screenshot, in both panel and revolver mode.
  - **Cameras** - the real MJPEG-fed camera grid, matching
    `cameras_panel.py`'s own `CamerasPanel`/`CameraCard` in full: real
    per-camera metadata (source type, IP/USB config, robot assignment),
    real USB/RTSP discovery and PTZ against `HYDRA-UMC-SERVER`'s own
    endpoints, and - genuinely new for this shell - a real LIVE video
    feed per camera, not a placeholder. A new `CameraFrameProvider`
    (`QQuickImageProvider`) feeds each real decoded MJPEG frame into QML
    as `image://cameraFrames/<id>/<frameVersion>`, refreshed by the same
    real reconnect-with-backoff stream loop the classic panel's own
    `CameraCard._run_stream()` already uses (`iter_mjpeg_frames()`,
    imported, never duplicated - that function already has its own real
    test, `verify_mjpeg_stream.py`). The live feed and the 3s status
    poll deliberately fire their own dedicated `_camerasChanged` signal
    rather than the shared one every other Property here listens on -
    otherwise a live video feed would force every other panel's own
    bindings to re-evaluate several times a second. A real, honestly-
    scoped limitation: that isolation only covers this panel's own two
    background sources - any OTHER panel's own poll still shares the
    general signal camera *config* edits still listen on, so a
    background update elsewhere could in principle still land while a
    user is mid-edit in a camera's own text field; fully isolating every
    timer in this app is real, separate future work, not done here.
  - **Flasher, both real instances (URTC/HYDRA-UMC)** - real CAN-OTA
    (and, for the Kinematic Brain, SPI-OTA) firmware flashing, matching
    `flasher_panel.py`'s own `FlasherPanel` in full: real tier/board
    selection with real reachability gating, real version query and
    flash progress against `can_ota.py`'s own mock simulation generator
    (fully usable ahead of real hardware) and its real hardware path for
    kinematicBrain/controllerBoard, real GitHub firmware fetch/download,
    and a real color-coded activity log. One generic bridge
    implementation covers both real nav keys (`urtc_flasher`/
    `hydra_flasher`), matching `main_window.py`'s own two separate
    `FlasherPanel(tiers=...)` instances rather than a single panel
    switching between tier sets. **Real bug caught by this panel's own
    on-screen screenshot**: the two `CheckBox`es' own default label
    color was nearly invisible against this app's dark background (the
    first real `CheckBox` in this shell) - a first attempt at a custom
    `contentItem` fixed the color but left the real indicator glyph
    overlapping the label text; fixed for real by using a plain,
    text-less `CheckBox` next to an independent sibling `Text` instead,
    confirmed with a follow-up screenshot.
  - **Tester, both real instances (URTC/HYDRA-UMC)** - real CAN-OTA
    runtime diagnostics, matching `tester_panel.py`'s own `TesterPanel`
    in full: global LED/OLED/F-RAM controls, real per-tool telemetry
    category text, a real safe self-test (comms/version and tier-
    specific checks only - never actuates anything at meaningful power,
    matching URTC-TESTER's own philosophy), and a real raw CAN bus
    monitor streaming real, if simulated, frames. Deliberately
    duplicates the Flasher's own target-selection block rather than
    sharing it with the new Flasher code above, matching this panel's
    own header on why (STUDIO's own `Tester.tsx`/`Flasher.tsx` do the
    same real duplication, so mirroring it here is the more faithful
    port). One generic bridge implementation covers both real nav keys
    (`urtc_tester`/`hydra_tester`). Rendered correctly on the first
    real on-screen screenshot - no new bugs found, applying every
    lesson this family's own earlier panels already paid for.
  - **3D Viewport - the 26th and last panel, completing this shell's own
    "redesign from zero"**: a real, live-posed 3D robot render (any of
    the 24 real STL-backed models, or the primitive-built "Generic"
    fallback), with the same orbit/pan/zoom mouse controls as the
    classic panel. Reuses the SAME real robot selection Robot Control/
    Trajectory already share - no separate combo box here either,
    matching the classic panel's own real behavior. Deliberately NOT
    built on Qt Quick 3D or `QQuickFramebufferObject` - both would force
    this whole app's Qt Quick backend off Windows' own real default
    (Direct3D11) onto OpenGL just to support one panel, plus real
    same-API GPU resource sharing with Quick's own render thread for the
    FBO path. Instead: a genuinely separate `QOpenGLContext`/
    `QOffscreenSurface`/`QOpenGLFramebufferObject`
    (`OffscreenRobotRenderer`, `render/viewport.py`), rendering
    synchronously on the same thread right after a real state change,
    fed to QML as a plain `QImage` through the same real
    `QQuickImageProvider` pattern already proven for Cameras' own live
    feed. `render/viewport.py` itself was split first, with zero
    behavior change to the classic `QMainWindow` app's own real
    `RobotViewport` (used in 13 places there): every real GL call and
    every piece of pose/camera state now lives in a new, context-
    agnostic `RobotGLRenderer`, shared by both the classic
    `QOpenGLWidget` and the new offscreen renderer - not a second,
    drifting copy of the rendering code. **Two real bugs found and
    fixed** during this panel's own work: 1) a genuinely reproducible
    segfault in `OffscreenRobotRenderer`'s own construction, isolated
    with a minimal file-logged repro script (a hard crash eats stdout) -
    a nested `doneCurrent()`/`makeCurrent()` cycle on the same standalone
    context (triggered by the real lazy mesh-load path running during
    initialization) left it in a state where the next
    `QOpenGLFramebufferObject` construction crashed; fixed with a real
    reentrancy counter so only the outermost call pair ever touches the
    context. 2) a real robustness gap this first bug's own investigation
    surfaced: a genuine GL-context construction failure (confirmed for
    real under this session's own headless test platform, which cannot
    create a real GL context here at all) would have propagated
    uncaught out of a real Qt signal handler in production; now caught
    once and reported honestly through the same "unsupported" message
    the classic panel already shows for an unrecognized robot model,
    never retried endlessly. Confirmed with a real on-screen screenshot
    (a real AR3 arm, correctly shaded, sharp at full display resolution
    - the real per-resize re-render, not a stretched fixed-size image).

## [0.4.1]

- Build version synchronized with `hydra-umc.project.json` and the repository-native version source.

## [0.4.0]

- Found while reviewing the code for improvements: removed
  a dangling reference to a private tracking document's filename from one
  of this file's own section headings - that file isn't tracked in this
  repo, and the section's own bullet points already describe the real
  fixes self-sufficiently.

## [0.3.9]

- **Real left navigation panel, matching HYDRA-UMC-STUDIO's own structural scheme** - real user feedback: SUITE's flat top-toolbar navigation didn't match STUDIO's own left-panel menu/submenu layout ("no tiene el mismo esquema de estructura que studio... con su panel izquierdo con los menu y submenus"). New `NavSidebar` (`ui/nav_sidebar.py`) ports that same real shape - a root menu plus 3 real drill-down submenus (Industrial/URTC/HYDRA-UMC, each with its own Back-to-Root control) - onto this app's own real dock system: every button shows+raises one of the same real `QDockWidget` panels the old toolbar buttons did, nothing about the underlying dockable/floatable/tabbable panel system changed. The command deck keeps only what a flat toolbar still suits (branding, live connection status, About); its 5 former nav buttons moved into the sidebar. New real test (`tests/verify_nav_sidebar.py`) diffs the sidebar's own dock-key coverage against `main_window.py`'s real `self._docks` 1:1, so a future dock added to one file and forgotten in the other fails a real test.

## [0.3.8]

- **Fixed a real permanent-freeze bug in the Cameras panel's own stream
  loop** - the SUITE-side port of the same live user report that fixed
  it in HYDRA-UMC-STUDIO (camera 4, 2 real streams: after enough
  switches, the feed stopped reconnecting at all). `_run_stream()` used
  to try exactly once - if `iter_mjpeg_frames()` ended after already
  showing real frames (the server's own camera-process supervisor
  killing and respawning a hung capture process, up to ~30s between its
  own attempts - see HYDRA-UMC-SERVER's CHANGELOG), this task just
  silently stopped: no error shown, the last real frame frozen on
  screen forever, no further attempt made unless an unrelated state
  broadcast happened to call `_start_stream()` again later. Now loops on
  its own with a real capped backoff (1.5s up to 15s), resetting to fast
  retries the moment a real frame arrives again - only `task.cancel()`
  (camera off, card removed) ends it.
- **New real PTZ (pan/tilt/zoom) control - IP cameras only**, matching
  HYDRA-UMC-STUDIO's own Vision Center one-to-one. A checkable toggle
  next to the video area reveals a real direction/zoom pad; each button
  sends a real continuous-move command on press and a real stop on
  release, through HYDRA-UMC-SERVER's new `POST /api/camera/:id/ptz`
  (new `HydraConnection.send_ptz()`). A camera with no real PTZ hardware
  shows the server's own honest error instead of pretending the move
  worked. New `BTN_PTZ_TOGGLE`/`MSG_PTZ_FAILED` keys × 7 languages. Real
  headless test coverage extended in `tests/verify_cameras_panel.py`
  (toggle visibility gated on source type, a real send call forwarding
  this camera's own host/credentials, an honest-failure response shown
  and not swallowed, the toggle hiding itself again on a USB switch).
- **Documentation audit: every community-health doc (`CODE_OF_CONDUCT.md`/`CONTRIBUTING.md`/`SECURITY.md`/`SUPPORT.md`/`LICENSE.md`/`installer/README.md`) is now actually linked from the README** (new "📚 Documentation & Community" section, all 7 languages) - a real gap found while checking every doc file's own README-linkage requirement: these 6 files existed and were content-accurate, but nothing in any README pointed to them, in any language. Cross-checked against `HYDRA-UMC-STUDIO`'s own README and found the identical pattern there too - likely an ecosystem-wide gap, not unique to this repo, tracked separately for the rest of the ecosystem.

- **Live 3D preview for the Pick & Place panel (`juanenPnP`/`lumenPnP`), real STL mesh, closing the last gap in this parity effort** - real port of STUDIO's own `LumenPnPRig.tsx`, the one tool-attachment module with a real merged mesh instead of primitive geometry. New `assets/meshes/lumenpnp/` (the 5 real `.stl` files - `base`/`y_carriage`/`x_carriage`/`z_carriage_n1`/`z_carriage_n2` - copied verbatim from `HYDRA-UMC-STUDIO/public/models/lumenpnp/`, tessellated from Opulo's own official FreeCAD source; see that folder's own `ATTRIBUTION.txt` for the full provenance and why, unlike STUDIO's own `.glb`-only loading, this app loads the raw `.stl` directly - the browser-specific WebGL context-lost bug that forced STUDIO onto a pre-merged `.glb` has no equivalent in a desktop PyOpenGL app, so no new mesh format support was needed, just the existing `mesh.py`/`load_link_set()` path every other robot mesh already uses). New `hydra_suite/render/pnp_rig.py`: `pnp_world_link_transforms()`, a real Cartesian-gantry chain (base fixed -> y_carriage translates world Y -> x_carriage translates local X -> z_carriage_n1/n2 translate local Z and each rotate about their own Z for their own nozzle) - not a serial joint chain like `kinematics.py`'s UR/quaternion families, and not the flat WORLD-space `Segment` list `module_rig.py`'s 4 primitive modules use either, since this rig genuinely moves per real axis values. `RobotViewport` gained a parallel `set_attached_pnp()` module-only mode (independent of `set_attached_module()`'s primitive path - the mesh-loading/draw path genuinely differs) with the same lazy-load-on-first-GL-context-availability pattern every robot's own mesh set already uses. `PickAndPlacePanel` now embeds its own `RobotViewport` side by side with the pose-preview sliders, live on enable/disable/machine-switch, and - the same real gap this pass also fixed in the CNC/Laser/Heated Bed/Vacuum Table port below - `_on_axis_changed()` now refreshes the preview immediately instead of waiting for the next state broadcast round-trip. Real headless test coverage added to `tests/verify_pick_and_place_panel.py`: the real gantry chain composition (base stays fixed, y/x carriages compose correctly, both nozzles share the same real position and differ only in rotation), `RobotViewport.set_attached_pnp()`'s pending-mesh-load cache path, and the panel driving its own embedded viewport from real enable/axis-change/machine-switch/disable transitions - plus a real GL-context smoke check (actual `.stl` load, actual GPU buffer build, actual paint pass) confirming the real triangle counts match STUDIO's own `ATTRIBUTION.txt` figures exactly (base 32,640 / y_carriage 23,858 / x_carriage 19,188 / each nozzle 5,474). This closes the tool-attachment live-3D-preview gap completely - all 5 modules that have one on STUDIO's own side now have one here too.
- **Live 3D preview for the CNC/Laser/Heated Bed/Vacuum Table config panels** - real port of STUDIO's own per-panel right-hand "3D Live View" (`SharedModule3DView.tsx`, a react-three-fiber `<Canvas>`), previously deliberately NOT ported because this app's own 3D renderer (`render/viewport.py`'s `RobotViewport`) had no support for rendering an attached tool module's own geometry at all - a real gap, not a shortcut, as that file's own former header comment said explicitly. New `hydra_suite/render/module_rig.py`: the same box/cylinder geometry as `SharedModule3DView.tsx` - same shapes, positions, and hex colors, at the same real mm-to-meter scale - for the 4 module types that have one on STUDIO's own side (`juanenCNC`/`juanenLaser` share `LumenStyleFrame`'s legs/rails/gantry/toolhead; `heatedBed`/`vacuumTable` get their own simpler stacks); any other module key (ATC, XY Table, Rack Manager, Pick & Place, Kinematic Brain Stage, Flasher, Tester) returns an empty segment list - none of those have a live preview on STUDIO's own side either, so a blank viewport there is faithful, not an omission. `RobotViewport` gained a real module-only rendering mode (`set_attached_module()`) that swaps out the normal robot/joint-chain draw path for a flat, non-animated segment list - checked and drawn BEFORE the robot registry lookup, so it never touches the existing per-robot rendering code. `ModuleConfigPanel` (the shared base behind `CncPanel`/`LaserPanel`/`HeatedBedPanel`/`VacuumTablePanel`) now embeds its own `RobotViewport` instance side by side with the settings form, matching STUDIO's own two-column layout, and keeps it live: enabling the module attaches the preview, disabling detaches it, and - a real gap caught while adding test coverage for this, not by inspection - editing the width/length spinbox now refreshes the preview immediately instead of waiting for the next state broadcast to round-trip back from the server, matching STUDIO's own reactive `<Canvas>` (`_on_size_changed()` now calls `_refresh_controls()` before pushing, not only after). The Pick & Place panel's own `juanenPnP`/`lumenPnP` preview is real GLB-mesh geometry on STUDIO's side (`LumenPnPRig.tsx`), a genuinely separate, larger piece of work (real mesh loading, not primitives) tracked apart from this pass, not silently faked here with a box. Real headless test coverage added to the existing `tests/verify_module_config_panel.py`: `RobotViewport.set_attached_module()`'s pending-rebuild cache path (attach/detach/an unported module key), and `ModuleConfigPanel` genuinely driving its own embedded viewport from real enable/width-change/disable state transitions - both passing, alongside the full existing suite and a full-tree `py_compile`.

- **Real live MJPEG video in the Cameras panel** - `iter_mjpeg_frames()` (new, `cameras_panel.py`) is a real client for the same proxied stream every camera card's metadata already pointed at: reads raw bytes off the wire and scans for JPEG SOI(0xFFD8)/EOI(0xFFD9) markers directly, the same real, proven approach `HYDRA-UMC-ANDROID-CONTROL`'s own `MjpegStreamParser.kt` uses (deliberately not parsing the multipart boundary/Content-Length headers - the marker scan works regardless of exact framing). Each camera card now starts a real `asyncio.Task` streaming `GET /api/camera/:id/stream` while connected, decoding each frame into a `QPixmap` and rendering it scaled into the card's own video area in place of the old LIVE/NO SIGNAL text; stops cleanly (task cancellation, not just a UI flip) on disconnect or when the camera leaves the roster. An oversized/corrupt frame (over the same real 1MB ceiling the Android parser uses) is silently skipped rather than killing the feed. Real headless test coverage (new `tests/verify_mjpeg_stream.py`: a real local HTTP server serving a real multipart stream, verifying exact byte-for-byte frame extraction, the oversized-frame-skip behavior, and a clean end when the server is unreachable - not mocked at the HTTP layer) plus the existing camera panel test suite and a full `MainWindow()` smoke construction - both passing. `README.md` (all 7 languages) and `docs/ROADMAP.md` updated to match - both had gone stale claiming this still didn't exist, caught during a real documentation review, not just the feature work itself. Also fixed a real, separate bug found during that same pass: `README_jpn.md`'s own panel-count bullet had garbled, nonsensical text from an earlier hand-transcribed Unicode edit this same session, and `README_zho.md` had been skipped entirely in that earlier real-11/11-panel-count fix - both corrected now.
- **Tester panel - the 11th and LAST panel of the SUITE/STUDIO parity gap, now complete (11/11).** New `hydra_suite/ui/panels/tester_panel.py`: real port of STUDIO's own `Tester.tsx` (448 lines, the largest single file in this whole parity effort) - CAN-OTA runtime diagnostics for a Robot Controller Board or (relayed through it) a robot's own URTC Tool Head, porting URTC-TESTER's own feature set (global LED/OLED controls, F-RAM query/erase, per-tool telemetry, safe self-test, raw CAN bus monitor). Reuses `can_ota.py` in full (shared with Flasher, as intended when that module was built) - including `mock_bus_monitor()`, ported but unused until now. Target-selection block (Board/Robot Slot/hop description/Query Version) deliberately duplicates `flasher_panel.py`'s own rather than sharing a base class - STUDIO's own `Tester.tsx` does the exact same literal duplication against `Flasher.tsx` (both import the same `canOta.ts` helpers but never share a target-selection component), so mirroring that duplication is the more faithful port, not a shortcut. Confirmed and preserved a real, honest boundary: UNLIKE Flasher, only Query Version reaches a real hardware path here - self-test/F-RAM/LEDs/bus monitor all need real STM32H745 APPLICATION-level commands that don't exist in the H745 firmware yet (still a FreeRTOS smoke-test stub), so those stay simulated regardless of transport setting, with an explicit UI note rather than silently pretending otherwise. Status LED/Ring LED/OLED mode/F-RAM state are real-but-local UI state, matching STUDIO's own plain `useState()` for all four exactly (none of them round-trip through `push_active_state()` on STUDIO's own side either - no real command exists yet to send them anywhere). Real per-tool-category telemetry section (thermal/motor/vacuum/binary/generic, matching STUDIO's own `TOOL_CATEGORY` map). Self-Test runs `can_ota.py`'s own real `mock_self_test()` async generator end to end. Raw Bus Monitor Start/Stop drives a real `asyncio.Task` wrapping `mock_bus_monitor()`, genuinely cancelled on Stop (not just a UI state flip - verified in the test below that frames actually stop arriving after Stop, not just that the button text changes). `TesterPanel` takes the same `tiers` parameter as `FlasherPanel` and is instantiated TWICE in `main_window.py` ("Tester Center"/"Hardware Tester", matching STUDIO's own `Dashboard.tsx` nav labels exactly). No new `models.py` accessors needed - reuses everything `can_ota.py`/Flasher's own port already added. New `HEADING_TESTER`/`NAV_TESTER_CENTER`/`NAV_HARDWARE_TESTER`/`LBL_GLOBAL_CONTROLS`/`LBL_STATUS_LED`/`LBL_RING_LED`/`LBL_OLED_*`/`LBL_FRAM*`/`BTN_FRAM_*`/`LBL_TOOL_TELEMETRY`/`LBL_TELEMETRY_*`/`LBL_SELF_TEST*`/`BTN_RUN_SELF_TEST`/`LBL_SELFTEST_*` (10 step labels)/`LBL_BUS_MONITOR`/`BTN_MONITOR_*`/`LBL_COL_*` - 48 new keys × 7 languages, on top of reusing every Board/Robot-Slot/version key Flasher's own port already added. Real headless test coverage (new `tests/verify_tester_panel.py`: real per-tool category mapping, per-option tier gating for a robot both with and without URTC/expansion, urtcHead-only section visibility, real local-state Global Controls/F-RAM, a complete real `mock_self_test` run rendering real step results, and a real bus-monitor start/verify-frames-arrive/stop/verify-frames-actually-stop cycle - genuine cancellation, not a UI-only toggle) plus a full `MainWindow()` smoke construction - both passing, alongside `tools/ci_validate.py` and a full-tree `py_compile`.

- **Flasher panel** (new `hydra_suite/can_ota.py` + `hydra_suite/ui/panels/flasher_panel.py`) - the 10th of 11 still-pending panels from the SUITE/STUDIO parity gap, and by far the largest real port so far. `can_ota.py` is a full real port of STUDIO's own `src/lib/canOta.ts` (510 lines) - the shared CAN-OTA/SPI-OTA transport used by both this panel and the upcoming Tester one: real pure helpers (hop description, chip names, slot addressing), a real CRC32 (`zlib.crc32` - same IEEE 802.3 polynomial STUDIO's own hand-rolled table computes, verified against the textbook `"123456789"` -> `0xCBF43926` check value), the real `mock_flash`/`mock_query_version`/`mock_self_test` async generators (page-by-page progress, per-tier timing, the same real anti-rollback/random-offline simulation), real GitHub firmware manifest fetching (`firmware_manifest.json`, not the Releases API - see that file's own header for the real history), and the real hardware transport (`hardware_query_version`/`hardware_start_flash`) reaching HYDRA-UMC-SERVER's own `/api/hardware/canota/*` routes via a new `HydraConnection.canota_request()` (`net/client.py`) - kept separate from the existing `_request_json()` only because a flash POST sends a raw `application/octet-stream` body, not JSON. `resolve_hardware_target()` reproduces STUDIO's own honest boundary exactly: Tier 3 (urtcExpansion) has no real tunnel hop yet and stays unreachable regardless of transport setting. `FlasherPanel` takes a `tiers` parameter and is instantiated TWICE in `main_window.py` (`URTC_TIERS`/`HYDRA_BRAIN_TIERS`), matching STUDIO's own `Dashboard.tsx` exactly (its "Flasher Studio" and "Firmware Update" nav entries are the same component with different tier sets, not two different components) - Board select with real per-option gating (urtcHead disabled when that robot's own `urtcConnected` is false, urtcExpansion disabled when `hasAdvancedExpansion()` says no), Robot Slot select (hidden for the robot-independent kinematicBrain tier), live hop-description readout, Query Version, firmware file loading (`QFileDialog` browse or GitHub manifest download with a real CRC32 verify against the manifest's own value), Allow Downgrade / Erase F-RAM options, Flash Now with a confirm dialog and a real progress bar driven either by the mock generator or (for `transport === 'hardware'`, Tier 0-1 only) the real HTTP call. New `ControllerView.kinematic_brain`/`set_kinematic_brain()` (the board's own firmware/identity record - deliberately distinct from `kinematic_brain_stage`, its LIVE gantry/bed/etc. state) and `RobotView.urtc_connected` accessors, plus `HydraState.can_ota_transport` (reads `settings.canOta.transport`, defaulting to `"mock"` exactly like STUDIO's own strict-equality check) on `models.py` - `controllerBoard`/`urtcHead`/`urtcExpansion` board state reuses the EXISTING generic `module()`/`set_module()` accessors, no new ones needed for those three. New `HEADING_FLASHER`/`NAV_FLASHER_STUDIO`/`NAV_FIRMWARE_UPDATE`/`LBL_BOARD`/`LBL_TARGET_*`/`LBL_ROBOT_SLOT`/`BTN_QUERY_VERSION`/`LBL_FIRMWARE_FILE`/`BTN_BROWSE_BIN`/`BTN_DOWNLOAD_GITHUB`/`LBL_ALLOW_DOWNGRADE`/`LBL_ERASE_FRAM`/`BTN_FLASH_NOW`/`MSG_CONFIRM_FLASH`/`FLASHER_PROGRESS_*` (all 8 phases) and more - 43 new keys × 7 languages. Real headless test coverage (new `tests/verify_can_ota.py`: pure helpers, the real CRC32 check value, `resolve_hardware_target`'s own Tier 3 boundary, and full real runs of `mock_query_version`/`mock_flash`/`mock_self_test` - not stubbed; new `tests/verify_flasher_panel.py`: per-option tier gating for both a robot with and without URTC/expansion, the kinematicBrain-vs-controllerBoard robot-slot visibility difference, real board-state display, and a complete real `mock_flash` cycle run through the panel's own actual `_do_flash()` path, ending with the board state genuinely patched) plus a full `MainWindow()` smoke construction - both passing, alongside `tools/ci_validate.py` and a full-tree `py_compile`.
- **Kinematic Brain Stage panel** (new `hydra_suite/ui/panels/kinematic_brain_stage_panel.py`) - the 9th of 11 still-pending panels from the SUITE/STUDIO parity gap. Control panel for the Kinematic Brain's OWN local 6-axis stage (STM32H745): X/Y1/Y2 dual-Y XY gantry, Z table/head height, E0 ATC revolver index, E1 conveyor (wired, not yet a built feature). UNLIKE every panel in this family so far, this is CONTROLLER-level state (`ControllerView.kinematic_brain_stage`), not per-robot - there is exactly one Kinematic Brain per controller, so this panel has no robot selector at all. Real XY gantry jog (7-step selector, X/Y1/Y2/Z buttons clamped to table bounds, live readout) + table width/length/height; heated bed (2 read-only thermistors, target temp, SSR toggle); ATC revolver (prev/next step with real modulo wraparound, tool-slot count, homed indicator); conveyor (install-gated running/stopped toggle + speed slider); 12 endstops (2 per axis); 3 fans, 10 pumps, 10 valves, each independently toggleable. New `ControllerView.kinematic_brain_stage`/`set_kinematic_brain_stage()` accessors plus a module-level `default_kinematic_brain_stage()` helper on `models.py`, matching STUDIO's own `createDefaultKinematicBrainStage()` real seed values exactly (600×400×150mm table, 6-slot revolver, etc.) - returned when the field is genuinely absent, same "never actually missing in practice" reasoning as the Rack Manager port, even though STUDIO's own component would render nothing at all in that edge case (`if (!activeController || !stage) return null`, no "Enable" affordance anywhere for this one). New `HEADING_KINEMATIC_BRAIN_STAGE`/`LBL_GANTRY`/`LBL_HEIGHT_Z`/`LBL_ATC_REVOLVER_E0`/`LBL_TOOL_COUNT`/`LBL_HOMED`/`LBL_NOT_HOMED`/`LBL_CONVEYOR`/`LBL_CONVEYOR_NOT_INSTALLED`/`BTN_MARK_INSTALLED`/`LBL_RUNNING`/`LBL_STOPPED`/`LBL_ENDSTOPS`/`LBL_FANS`/`LBL_PUMPS`/`LBL_VALVES` keys × 7 languages (reusing existing generic `LBL_STEP`/`LBL_WIDTH_X`/`LBL_LENGTH_Y`/`HEADING_HEATED_BED`/`LBL_THERMISTOR_1`/`LBL_THERMISTOR_2`/`LBL_TARGET_TEMP`/`BTN_SSR_ON`/`BTN_SSR_OFF` keys for everything already shared with other panels - `LBL_ATC_REVOLVER_E0` deliberately NOT reusing the existing `LBL_ATC_REVOLVER` key, which already means the plain word "Revolver" as an ATC type-option label elsewhere and would have been wrong here). Real headless test coverage (new `tests/verify_kinematic_brain_stage_panel.py`: field round-trip including the "missing field doesn't get silently written back" check, XY jog with clamping, heated bed, ATC step with real modulo wraparound, conveyor install/run/speed, and independent endstop/fan/pump/valve toggles) plus a full `MainWindow()` smoke construction - both passing, alongside `tools/ci_validate.py` and a full-tree `py_compile`.

- **Pick & Place config panel** (new `hydra_suite/ui/panels/pick_and_place_panel.py`) - the 8th of 11 still-pending panels from the SUITE/STUDIO parity gap. NOT built directly on `ModuleConfigPanel`: unlike CNC/Laser (one module key per panel instance), this ONE panel switches between TWO real module keys (`juanenPnP`/`lumenPnP`) via its own in-panel Machine combo, reusing `RobotView.module()`/`module_enabled()`/`set_module()`'s existing generic accessors directly rather than instantiating `ModuleConfigPanel` twice. Confirmed and preserved a real observation from STUDIO's own source: `isPnpMachine` is always `true` given the Machine combo only ever offers those two values, so its own plain width/length branch (same shape as CNC/Laser) is real but currently unreachable - ported anyway rather than collapsed away, in case a 3rd machine type is ever added on either side. The reachable PnP branch is a manual pose-preview control (5 sliders - X/Y/Z axis position plus 2 nozzle rotations) using STUDIO's own real fixed hardware bounds (433mm/487mm/90mm travel, ±180° rotation) - no live firmware feed for either PnP machine exists anywhere in the ecosystem yet, matching that file's own comment. Reset writes size defaults AND all 5 axis fields to 0 in one call, matching `handleReset()` exactly. New `HEADING_PICK_AND_PLACE`/`LBL_MACHINE`/`LBL_PNP_POSE_PREVIEW`/`LBL_PNP_AXIS_X`/`LBL_PNP_AXIS_Y`/`LBL_PNP_AXIS_Z`/`LBL_PNP_NOZZLE1`/`LBL_PNP_NOZZLE2` keys × 7 languages (reusing existing generic module keys for everything else). No new `models.py` accessors needed - the existing generic `module()` family already covered this shape. Real headless test coverage (new `tests/verify_pick_and_place_panel.py`: default machine, enable, PnP axis edits, reset, and - the real risk this shape introduces - that switching machines and editing one never leaks into the other's own stored data) plus a full `MainWindow()` smoke construction - both passing, alongside `tools/ci_validate.py` and a full-tree `py_compile`.
- **Rack Manager config panel** (new `hydra_suite/ui/panels/rack_config_panel.py`) - the 7th of 11 still-pending panels from the SUITE/STUDIO parity gap. NOT built on `ModuleConfigPanel`: `rackSystem` nests two real sub-racks (rack1/rack2, each its own type/capacity/usableSlots/basePickupPos), a shape none of that family's single-module panels have. `rackSystem` itself is never undefined on the TypeScript side (unlike `atc`/`xyTable`) - `RobotView.rack_system` returns the same real seed default STUDIO's own `createDefaultRobots()` uses when genuinely absent, rather than crashing on an edge case STUDIO's own source (no optional chaining on `selectedRobot.rackSystem.enabled`) doesn't defend against either. Faithfully reproduces a real, easy-to-miss quirk instead of fixing it here: each rack's own Reset button does NOT reference its own `rackId` in STUDIO's source - clicking Reset on EITHER rack always resets BOTH rack1 and rack2 together (and force-enables the system). Real per-rack type select (None/Input/Output), capacity slider (1-24), a usable-slots grid, and a base pickup position editor (6 joints + table tx/ty, gated on `hasXYTable` same as XY Table/ATC). New `RobotView.rack_system`/`set_rack_system()` accessors plus module-level `default_rack()`/`default_rack_system()` helpers on `models.py`. New `HEADING_RACK_MANAGER`/`LBL_RACK1`/`LBL_RACK2`/`LBL_RACK_TYPE`/`LBL_DISABLED`/`LBL_INPUT_RACK`/`LBL_OUTPUT_RACK`/`LBL_CAPACITY`/`LBL_USABLE_SLOTS`/`LBL_BASE_PICKUP_POS` keys × 7 languages (reusing the existing generic `BTN_RESET_MODULE`/`LBL_NO_MODULE_ASSIGNED`/`BTN_ENABLE_MODULE`/`BTN_REMOVE_MODULE` keys - `BTN_REMOVE_MODULE`'s existing "Remove Module" text is what STUDIO's own `RackConfigView.tsx` actually renders too, despite its own source literally saying `t('modules.remove_module', 'Remove Rack')` - the inline `'Remove Rack'` fallback never fires since the `modules.remove_module` key is already defined as "Remove Module" in every real locale file, confirmed by reading STUDIO's own `en.json`). No live 3D preview to omit here - `RackConfigView.tsx` itself has none either. Real headless test coverage (new `tests/verify_rack_config_panel.py`: field round-trip including the "missing rackSystem doesn't get silently written back" check, empty state, enable, type/capacity/slot edits including padding a short `usableSlots` array on an out-of-range toggle, base pickup position edits, the both-racks-reset-together quirk, disable) plus a full `MainWindow()` smoke construction - both passing, alongside `tools/ci_validate.py` and a full-tree `py_compile`.

- **XY Table config panel** (new `hydra_suite/ui/panels/xy_table_panel.py`) - the 6th of 11 still-pending panels from the SUITE/STUDIO parity gap. NOT built on `ModuleConfigPanel`: STUDIO keeps `hasXYTable: boolean` and `xyTable: {...}` as two genuinely separate fields (unlike every `ModuleConfigPanel`-family module's single `{enabled, size}` shape, and unlike ATC's own "presence of the key is the state" shape too). Faithfully reproduces a real quirk this surfaced: STUDIO's own `handleJog()`/`handleSizeChange()` both no-op until a real `xyTable` object exists - only `handleReset()` unconditionally creates one, so Enable then Reset is the real required sequence before jog/size do anything; also reproduces the same kind of two-different-defaults quirk found in the Vacuum Table port (display fallback 500mm vs. the 300mm `handleReset()` actually writes) rather than collapsing either one. Real robot selector, size (width/length mm), a manual jog control (7-step selector from 0.01mm to 100mm, X/Y jog buttons clamped to table bounds, live position readout), Reset, Remove, and Save Config (`QFileDialog` JSON export, matching STUDIO's own `saveConfig()` - no Load, since STUDIO's own source has none either). New `RobotView.xy_table`/`set_xy_table()`/`set_has_xy_table()` accessors on `models.py`. New `HEADING_XY_TABLE`/`GROUP_JOG_CONTROL`/`LBL_STEP` keys × 7 languages (reusing the existing generic `BTN_RESET_MODULE`/`LBL_NO_MODULE_ASSIGNED`/`BTN_ENABLE_MODULE`/`BTN_REMOVE_MODULE`/`LBL_WIDTH_X`/`LBL_LENGTH_Y`/`BTN_SAVE_CONFIG`/`GROUP_MODULE_SETTINGS` keys the other module panels already share). Same live-3D-preview omission as the rest of this family. Real headless test coverage (new `tests/verify_xy_table_panel.py`: field round-trip, empty state, enable-writes-flag-only, size/jog no-op before Reset, Reset default vs. display default, size/jog write-back with clamping, disable-keeps-data) plus a full `MainWindow()` smoke construction - both passing, alongside `tools/ci_validate.py` and a full-tree `py_compile`.
- **Cameras panel: real IP (RTSP) camera support + Assigned Robot** (`hydra_suite/ui/panels/cameras_panel.py`) - the SUITE-side port of the real Source Type toggle just added to HYDRA-UMC-STUDIO's own `Config.tsx`/`CamerasView.tsx` (see that repo's own CHANGELOG), per the standing "every STUDIO novelty gets a SUITE equivalent" rule. Each camera card now has a real Assigned Robot dropdown (previously not exposed in SUITE at all) and a USB/IP Camera toggle: USB mode keeps the existing Hardware Source field (previously also missing from this panel - `/dev/video0` style path), IP mode adds real, generic RTSP fields - Host/IP Address, RTSP Port (spin box, defaults to 554), RTSP Path, Username, Password - deliberately not tied to any one camera brand, matching `HYDRA-UMC-VISION-STREAMER`'s own `CameraConfig(source_type=...)` field for field. New `CameraView.assigned_robot_id`/`source_type`/`hardware_source`/`ip_host`/`rtsp_port`/`rtsp_path`/`ip_username`/`ip_password` accessors on `models.py` (`RTSP_DEFAULT_PORT = 554` constant), all optional so every existing saved camera entry keeps working unchanged (`source_type` undefined reads as `"usb"`, same as STUDIO). `assigned_robot_id` is written back as a real JSON number, not a string - STUDIO's own robot-toggle path does a strict `===` comparison against it. New `LBL_ASSIGNED_ROBOT`/`OPT_NONE_FLOATING`/`LBL_SOURCE_TYPE`/`BTN_SOURCE_USB`/`BTN_SOURCE_IP`/`LBL_HARDWARE_SOURCE`/`LBL_IP_HOST`/`LBL_RTSP_PORT`/`LBL_RTSP_PATH`/`LBL_IP_USERNAME`/`LBL_IP_PASSWORD` keys across all 7 languages. Real headless test coverage (new `tests/verify_cameras_panel.py`: `CameraView` field-by-field round trip including the int-not-string assertion on `assigned_robot_id`, plus real `CamerasPanel` widget wiring - card creation from real state, Source Type page switching, robot-combo population, and field edits round-tripping through the panel's own real callback path) - passing, alongside the repo's real CI checks (`tools/ci_validate.py`, full-tree `py_compile`).

- **ATC (Automatic Tool Changer) config panel** (new `hydra_suite/ui/panels/atc_tools_panel.py`) - the 5th of 11 still-pending panels from the SUITE/STUDIO parity gap, and the first NOT built on `ModuleConfigPanel` (STUDIO's own `selectedRobot.atc` is a fundamentally different shape than every other module: `undefined` when unconfigured, a full `ATCConfig` object otherwise, no separate `enabled` flag - see that file's own header for why sharing the base class would have meant inventing fields STUDIO doesn't have). Real port of STUDIO's `ATCToolsConfig.tsx` (465 lines): 3 real layout modes (vertical panel, horizontal panel, revolver), the same 25-item real URTC tool catalog per slot (kept untranslated, matching STUDIO's own source, which never wraps these in `t()` either), a real 6-joint + optional table-XY position editor per slot and for the revolver's own base pickup position, JSON export/import of the whole config (`QFileDialog`, first use of it in this app), and a real graphic representation - a grid of slots or a circular revolver layout - built from scratch with `QPainter` (`AtcGraphicsWidget`), matching STUDIO's own from-scratch CSS/div graphic 1:1 in structure. New `RobotView.atc`/`set_atc()`/`has_xy_table` accessors on `models.py` (deliberately separate from `module()`/`module_enabled()`, whose `{enabled: bool, ...}` shape doesn't fit this one). New `HEADING_ATC`/`LBL_ATC_*`/`BTN_EDIT_POS`/`LBL_TOOL_ASSIGNMENTS`/`BTN_LOAD_CONFIG`/`BTN_SAVE_CONFIG`/`MSG_ATC_INVALID_CONFIG` keys × 7 languages (reusing the existing generic `BTN_RESET_MODULE`/`LBL_NO_MODULE_ASSIGNED`/`BTN_ENABLE_MODULE`/`BTN_REMOVE_MODULE` keys the other module panels already share, parameterized with `machine="ATC"`, rather than duplicating them). Also corrected a stale `CameraView` docstring claiming no real camera hardware/stream exists anywhere in this ecosystem - real as of today (`HYDRA-UMC-VISION-STREAMER`'s own `stream serve`, proxied through `HYDRA-UMC-SERVER`'s `GET /api/camera/:id/stream`, verified end to end against a real USB webcam); a real live viewport for it in this app (matching STUDIO's own CameraPIP) is still separate, not-yet-done work, tracked honestly rather than left implying a hardware limitation that no longer exists. Real headless test coverage (new `tests/verify_atc_tools_panel.py`: `atc`/`set_atc`/`has_xy_table` round-trip, enable/tool-assignment/position-edit/grid-change/type-switch/reset/remove, and the `hasXYTable` gate on the position editor's table fields) plus a full `MainWindow()` smoke construction - both passing. Same live-3D-preview omission as the rest of this family (`render/viewport.py` has no attached-module geometry support yet) - the 2D graphic representation above is a full, real port, not a placeholder for it.
- **Vacuum Table tool-attachment config panel** (new `hydra_suite/ui/panels/vacuum_table_panel.py`, docked next to CNC/Laser/Heated Bed) - the 4th of 11 still-pending panels from the SUITE/STUDIO parity gap. Adds a real Pump on/off toggle and a real Valve open/closed toggle via `ModuleConfigPanel`'s extension hooks. Also fixed a real inconsistency this panel surfaced: STUDIO's own `VacuumTableConfig.tsx` displays a 500mm width/length fallback on enable (same as CNC/Laser/HeatedBed) but its own `handleReset()` writes 100mm instead - two different numbers for the same module. `ModuleConfigPanel`'s single size-default hook was split into `_display_default_size_mm()` (enable-time UI fallback, unchanged at 500 for every module) and `_reset_size_mm()` (the value Reset actually writes, 500 for CNC/Laser/HeatedBed, 100 for VacuumTable) so this real quirk is reproduced faithfully instead of silently picking one of the two numbers. Also stopped `_on_enable()` from persisting a `size` default at all (STUDIO's own `handleToggle()` doesn't either - it writes only `enabled`), matching the source exactly; CNC/Laser/HeatedBed's own display behavior is unaffected since 500 is still what the fallback shows. New `HEADING_VACUUM_TABLE`/`GROUP_VACUUM_CONTROLS`/`BTN_PUMP_ON`/`BTN_PUMP_OFF`/`BTN_VALVE_OPEN`/`BTN_VALVE_CLOSED` keys × 7 languages. Real headless test coverage extended in `tests/verify_module_config_panel.py` (enable persists no size, pump/valve write-back, reset writes the module's own 100mm default) plus a full `MainWindow()` smoke construction - both passing.

- **Heated Bed tool-attachment config panel** (new `hydra_suite/ui/panels/heated_bed_panel.py`, docked next to CNC/Laser) - the 3rd of 11 still-pending panels from the real, standing SUITE/STUDIO parity gap. Ports STUDIO's own `HeatedBedConfig.tsx` on top of the existing `ModuleConfigPanel` (robot selector, enable/disable, width/length, reset) via 4 new extension hooks on that shared base class (`_build_extra_settings`/`_refresh_extra_controls`/`_extra_default_fields`/`_extra_reset_fields`, no-ops for CNC/Laser) rather than duplicating the shared shape a third time: a real SSR on/off toggle, a user-set target temperature, and two read-only thermistor readouts (`currentTemp1`/`currentTemp2` - live telemetry fields this panel displays, never simulates). New `HEADING_HEATED_BED`/`GROUP_HEATING_CONTROLS`/`LBL_TARGET_TEMP`/`LBL_THERMISTOR_1`/`LBL_THERMISTOR_2`/`BTN_SSR_ON`/`BTN_SSR_OFF` keys across all 7 languages. Same live-3D-preview omission as CNC/Laser (`render/viewport.py` has no attached-module geometry support yet). Real headless test coverage extended in `tests/verify_module_config_panel.py` (enable defaults, target-temp/SSR write-back, reset, and rendering real live telemetry from state) plus a full `MainWindow()` smoke construction - both passing.
- **Real About dialog**, matching HYDRA-UMC-STUDIO's own `About.tsx`: the
  single-line `QMessageBox` is now a proper `AboutDialog` with the animated
  logo, a colored HYDRA-UM-C wordmark, a tagline, a one-paragraph
  description, and real Version/Author/Email/License rows (email is a
  clickable `mailto:` link). New `ABOUT_TAGLINE`/`ABOUT_DESCRIPTION`/
  `ABOUT_VERSION`/`ABOUT_AUTHOR`/`ABOUT_EMAIL`/`ABOUT_LICENSE`/`BTN_CLOSE`
  keys across all 7 languages, replacing the old single `MSG_ABOUT_BODY`
  string - full key parity verified across every language file.
- **Fixed: command deck rendered as a blank black bar.** A later revision
  moved the command deck into a `QQuickWidget`/QML island (matching
  HYDRA-UMC-UPDATER's own renderer) - real per-project screenshots showed
  it painting solid black in this QMainWindow, every time, with no console
  error: a `QQuickWidget` embedded inside a `QToolBar` inside a real
  `QDockWidget`-based main window never got a correctly composited native
  surface, even though the identical QML renders perfectly in UPDATER -
  because UPDATER is a pure `QQmlApplicationEngine` window with no
  competing widget tree around it, not a `QMainWindow` with dockable
  panels. Reverted the deck to plain `QToolBar`/`QLabel`/`QToolButton`
  widgets (the original, working implementation) - real per-project
  screenshots now confirm the logo, title, navigation buttons and status
  chips all render correctly. The orphaned QML/bridge files were moved
  out of the repo rather than deleted.
- **Fixed: Robot Control's own Joints clipped under the default dock
  split.** The top row (Servers/Overview/3D Viewport/Robot Control) and
  the bottom tab group shared height roughly 50/50 by default, which cut
  off Robot Control's own J5/J6 sliders and the Playback/Acceleration
  controls below them - real screenshots confirmed it. The top row now
  gets a real, explicit majority of the vertical space via
  `resizeDocks(..., Qt.Orientation.Vertical)`, same mechanism already
  used for the Viewport/Robot Control horizontal split.
- **Visual command deck**: added a persistent top-level command surface that
  raises Suite's real Overview, Robot Control, Cameras, Trajectory and Logs
  docks. It reports the actual active connection state, selected target and
  UTC clock rather than showing hard-coded operational data.
- **Unified ecosystem visual language**: refreshed the industrial Qt style
  with the deep-navy, cyan and readable technical-control palette established
  by HYDRA-UMC-UPDATER. Added the official HYDRA-UMC SVG/ICO mark for the
  window, taskbar and command deck (the deck's own logo is a real, animated
  `QSvgWidget` over the source SVG, not a static bitmap). The
  source SVG and reproducible ICO remain first-class project assets. The QSS
  now uses the same 16px section shells, 11px metric cards and 10px interactive
  controls as the Updater command deck.
- Added the command-deck labels to all seven Suite language files and
  synchronized the public README languages with the real visual behavior.

## [0.3.7]

- **Setup Camera now shows one real, editable path field per discovered
  stream** - STUDIO/SUITE parity, same real bug found via live user
  testing: a camera whose last "Discover Path" run found 2+ real
  streams had nowhere to show/edit the 2nd one, only the primary
  `rtsp_path` field existed. `CameraCard` now shows up to 3 extra
  labelled, editable fields (real hardware in this ecosystem has never
  shown more than 2, so a small fixed pool rather than fully dynamic
  Qt layout mutation) - editing the field matching the CURRENTLY
  selected stream also updates the live `rtsp_path`, editing another
  just updates its own stored path for when that stream gets selected
  later. A fresh discovery still autofills every field it found.
- **Switching streams in the type combobox now reconnects immediately**,
  instead of waiting for whatever incidental state broadcast happens to
  trigger the next `refresh()` - real behavior parity with the
  underlying bug HYDRA-UMC-STUDIO's own CamerasView.tsx had (its own
  fix: see that repo's CHANGELOG). `_on_type_combo_changed()` now stops
  and restarts this card's own MJPEG stream task the moment `rtsp_path`
  actually changes, rather than leaving the old frame on screen until
  something else happens to refresh it.
- Real assertion coverage extended in `tests/verify_cameras_panel.py`
  for the extra path fields (visibility, autofill, and that editing the
  active vs. an inactive one has the right effect on the live
  `rtsp_path`). Full existing suite unaffected (every other
  `verify_*.py` still passes).

## [0.3.6]

- **Stopped is a real status now, not a red "error" badge** - the
  client half of HYDRA-UMC-SERVER's fix for a real bug: a camera
  toggled off used to leave its real capture process alive, silently
  burning CPU/memory (see that repo's own CHANGELOG). Now that the
  server genuinely stops that process and reports a real `"stopped"`
  status, `CameraCard`'s own badge shows it in its own neutral grey
  (new `STATUS_STREAM_STOPPED` key × 7 languages) instead of falling
  back to a raw, untranslated `"STOPPED"` string in the red error
  color a status it didn't recognize used to get.

## [0.3.5]

- **Real multi-stream RTSP support - STUDIO/SUITE parity.** A real IP
  camera on this ecosystem's own network can expose more than a fixed
  Main/Sub pair - HYDRA-UMC-SERVER's own `discoverRtspPath()` used to
  stop scanning at the first candidate that answered, so a camera with
  2+ real streams only ever surfaced whichever one happened to be
  tried first (see that repo's own CHANGELOG). New `models.py`'s
  `ip_stream_labels()` (mirrors HYDRA-UMC-STUDIO's own `ipStreamLabels()`
  exactly) derives the real option list from a camera's own new
  `discovered_stream_paths` field: 1 stream -> Main only, 2 -> Main/Sub,
  3+ -> Main/Sub Stream 1/Sub Stream 2/... `CameraCard`'s own type
  combobox now builds its IP options from this instead of the old fixed
  pair - picking a different one is a real behavior change, not just a
  label: it re-points that camera's own `rtsp_path` at the corresponding
  discovered stream, which the server's own process supervisor picks up
  and respawns the real capture for. A fresh "Discover Path" run now
  records the FULL found list, not just the first, and resets the
  selection to Main by default. Real assertion coverage extended in
  `tests/verify_cameras_panel.py` for the 2-stream and 3-stream cases
  (dynamic option lists, and that selecting a numbered Sub option
  actually switches `rtsp_path`).

## [0.3.4]

- **Camera discovery + real live status - STUDIO/SUITE parity.** Mirrors
  HYDRA-UMC-STUDIO's own Config.tsx additions for HYDRA-UMC-SERVER's new
  camera-process supervisor (`reconcileCameraProcesses()`,
  `GET /api/cameras/status`, `POST /api/camera/discover-rtsp-path`,
  `GET /api/camera/discover-usb-devices` - see that repo's own
  CHANGELOG). `CameraCard` (`cameras_panel.py`) gets a real per-camera
  status badge (polled every 3s, running/starting/error color-coded,
  real `lastError` in the tooltip), a "Discover USB Devices" button
  (lists real indices the server's own `cv2.VideoCapture` probe found,
  picking one fills `hardwareSource` with the real platform-correct
  value - a bare index on Windows, `/dev/videoN` on Linux/CM5), and a
  "Discover Path" button for IP cameras (tries this ecosystem's own
  known-real RTSP paths server-side, never invents one, reports exactly
  which ones were tried on failure). No separate "Apply" button needed
  here - unlike STUDIO's own 500ms-debounced save, this app's
  `push_active_state()` already writes on every field edit immediately.
  New `HydraConnection.fetch_camera_status()`/`discover_rtsp_path()`/
  `discover_usb_devices()` follow the existing `_request_json()`-
  delegating one-liner pattern.
- **Type combobox now context-sensitive to source type.** `CAMERA_TYPES`
  gained `"IP Vision Camera Main Stream"`/`"IP Vision Camera Sub Stream"`
  (a real IP camera in this ecosystem can expose 2 real RTSP streams at
  once) alongside the existing `"USB Vision Camera"` and the 3 Thermal
  options (left unconditional - no thermal-sensor functionality yet).
  `CameraCard`'s own type combobox now only offers the pair matching the
  camera's real `sourceType` (mirrors HYDRA-UMC-STUDIO's own
  `CamerasView.tsx` combobox split) instead of always listing all
  options - a `type` value no longer valid for the current
  `sourceType` falls back to that list's own first entry rather than
  leaving Qt's combobox in a blank/mismatched state. Toggling source
  type (USB <-> IP) auto-normalizes a stale `type` label the same way
  Config.tsx's own onClick handlers do, leaving a Thermal selection
  untouched either way.
- Real assertion coverage added to `tests/verify_cameras_panel.py` for
  all of the above (combobox context-sensitivity across both directions
  of the source-type toggle, the Thermal-survives-a-toggle case, the
  status badge, and both discovery round trips against a fake
  `HydraConnection`) - all passing, plus the full existing suite
  unaffected. `npx`-equivalent `tsc`/build not applicable here; ran
  every `tests/verify_*.py` and `smoke_test_app.py` in this repo's own
  `.venv` with no regressions.

## [0.3.3]

- Build version synchronized with `hydra-umc.project.json` and the repository-native version source.

## [0.3.2]

- Build version synchronized with `hydra-umc.project.json` and the repository-native version source.

## [0.3.1]

- Build version synchronized with `hydra-umc.project.json` and the repository-native version source.

## [0.3.0]

- Build version synchronized with `hydra-umc.project.json` and the repository-native version source.

## [0.2.9]

- Build version synchronized with `hydra-umc.project.json` and the repository-native version source.

## [0.2.8]

- Build version synchronized with `hydra-umc.project.json` and the repository-native version source.

## [0.2.7]

- Build version synchronized with `hydra-umc.project.json` and the repository-native version source.

## [0.2.6]

- Build version synchronized with `hydra-umc.project.json` and the repository-native version source.

## [0.2.5]

- Build version synchronized with `hydra-umc.project.json` and the repository-native version source.

## [0.2.4]

- Build version synchronized with `hydra-umc.project.json` and the repository-native version source.

## [0.2.3]

- Build version synchronized with `hydra-umc.project.json` and the repository-native version source.

## [0.2.2]

- Build version synchronized with `hydra-umc.project.json` and the repository-native version source.

## [0.2.1]

- **CNC and Laser tool-attachment config panels** (new `hydra_suite/ui/panels/cnc_panel.py`/`laser_panel.py`, docked next to the existing Ecosystem/Admin panels) - the first 2 of 11 still-pending panels from the real, standing gap between SUITE and HYDRA-UMC-STUDIO's own per-tool config screens. STUDIO's own `CNC.tsx`/`Laser.tsx` are byte-for-byte identical components aside from the module key/heading/icon, so both are backed by one shared implementation, `ui/panels/module_config_panel.py`'s `ModuleConfigPanel`: a robot selector, a real empty state when no module is configured yet, enable/disable, width/length (mm) size fields, and a reset action - all writing through `SuiteController.push_active_state()`, matching STUDIO's own `updateRobot()` full-tree write.

- **`RobotView.module()`/`module_enabled()`/`set_module()`** (new, `hydra_suite/models.py`) - a generic accessor for any tool-attachment's own config block (`juanenCNC`, `juanenLaser`, and future ones), mirroring STUDIO's own generic `selectedRobot[machineType]` indexing instead of a hardcoded property per module.
- Deliberately does **not** port `CNC.tsx`/`Laser.tsx`'s own right-hand live 3D preview (a react-three-fiber `<Canvas>`) - SUITE's own 3D viewport (`render/viewport.py`) is a from-scratch renderer with no existing support for an attached tool module's own geometry, and building that is real, separate work. The functional config surface (enable/disable, size, reset) is unaffected.
- Real headless test coverage: `tests/verify_module_config_panel.py` (constructs real Qt widgets, feeds a real `HydraState` through `SuiteController.active_state_changed`, asserts on the enable/size-change/disable/reset round-trip and that `CncPanel`/`LaserPanel` each read their own module key independently). `python tools/ci_validate.py`: PASS.

## [0.2.0] - Ecosystem Services panel reaches parity with STUDIO's own 0.3.7

- **`EcosystemServicesPanel` brought up to STUDIO's `EcosystemServices.tsx`
  0.3.7 feature set** - real request: keep SUITE's own menus/panels
  functionally similar to STUDIO's, its real difference being that SUITE
  can hold several `HydraConnection`s at once and switch which one is
  active (`SuiteController.connections`), where STUDIO only ever talks
  to the one Server it's loaded from. Added: the same 5-state health
  color (green=running, red=stopped, amber=a real error - systemd's own
  `ActiveState: "failed"`, or "active" yet its own declared port probes
  down - slate=N/A), the version shown large inside the status badge,
  real host:port/PID chips (`serviceHost`/`servicePort` from a port
  probe, `pid` from an opt-in `service.systemd_unit` probe,
  independent signals), 4 new stat tiles (Running/Stopped/Error/N/A)
  alongside Total/Live/Families, and admin-only Start/Stop/Restart
  buttons per card (only for a project that declares
  `service.systemd_unit`) calling HYDRA-UMC-SERVER's own
  `POST /api/ecosystem/service/:unit/:action` (see that repo's own
  `[0.3.7]`) - Stop/Restart confirm first via `QMessageBox`, Start
  fires immediately, only the acting card's own buttons disable while
  in flight. New `HydraConnection.control_service()` in `client.py`.
- **`AdminLogsPanel` gets a real Clear button**, same "remember the
  newest line at the moment Clear was pressed, only show what comes
  after it in later polls" behavior as STUDIO's own `AdminLogs.tsx` -
  unlike that React component, this panel is a real `QWidget` kept
  alive for the app's whole lifetime (built once in `main_window.py`,
  shown/hidden on tab switch, never torn down), so a plain instance
  attribute already survives navigation with no extra state-lifting
  needed.
- Updated the panel's own stale footer note (still said start/stop was
  "not built yet").
- `BTN_CLEAR` and 20 new service-status/action keys added to all 7
  language files.

## [0.1.9]

- Build version synchronized with `hydra-umc.project.json` and the repository-native version source.

## [0.1.8] - Joint jog now atomic + debounced; speed/acceleration now debounced

- **`hydra_suite/ui/panels/robot_control.py`** - the joint knob/slider
  (`JointRow`) now fires the real atomic `jog` command instead of
  mutating state and calling `push_active_state()`'s own full-tree
  read-modify-write - the same real gap class (DISEÑO_SYNC_DELTAS.txt
  CAUSA A) already fixed for this panel's own speed/acceleration
  sliders, just never fixed for the joint knob itself until now. Sends
  the real `joints` override contract `server.ts`'s own `"jog"` case
  accepts (`axis:'x'`/`amount:0`/`target:'robot'` + an explicit 6-joint
  override) - the same mechanism `HYDRA-UMC-STUDIO`'s `handleJ1Jog()`/
  `HYDRA-UMC-ANDROID-CONTROL`'s `jogJ1()` already use for a single-joint
  absolute set.
- **`hydra_suite/net/client.py`** - `HydraConnection.send_command()`
  gained a real `debounce_ms` parameter: the optimistic `local_mutate`
  still applies instantly on every call (so a dragged
  `RotaryKnob`/`QSlider` still gets per-tick visual feedback), but the
  real network POST is now coalesced - any still-pending send for the
  same command name is cancelled before scheduling a new one, so a fast
  drag collapses into a handful of real requests instead of one per
  mouse-move tick. Same real mechanism `HYDRA-UMC-ANDROID-CONTROL`'s own
  `sendAtomicCommand(debounceMs=...)` already uses, and
  `HYDRA-UMC-IOS-CONTROL`/`HYDRA-UMC-DSI`'s own
  `RobotViewModel._sendAtomicCommand(debounce:...)` now use too (fixed
  this same session). The joint knob uses a 50ms debounce; the speed/
  acceleration sliders (previously undebounced despite already using the
  atomic path) now use 300ms, matching Android's own `setSpeed()`.
- **Added `tests/verify_send_command_debounce.py`** (new) - exercises
  the real `HydraConnection.send_command()` debounce state machine
  directly (only `httpx.AsyncClient.post` is monkeypatched, not the
  debounce logic itself): a rapid burst for the same command collapses
  into exactly one real POST carrying the last value; two different
  command names never coalesce into each other; `debounce_ms=0` still
  sends immediately with zero behavior change for every existing caller.

## [0.1.7] - Real, deterministic coverage for net/discovery.py's pure logic; chinese/Japanese language support and Windows/Linux installer scripts

- **Added `tests/verify_discovery.py`** (new) - net/discovery.py's
  subnet-scan and real mDNS discovery (`_hydra._tcp`, matching the
  service `server.ts`/`HYDRA-UMC-IOS-CONTROL` already use) were already
  real and complete, but had zero automated coverage: `test_net_manual.py`
  only exercises `probe_host()` against an already-running real server,
  by hand, and can't run in CI. This new script needs no network, no
  real server, and no zeroconf multicast socket - it verifies
  `candidate_hosts_for()`'s pure `/24` enumeration directly, and
  `discover_servers()`'s own `(host, port)` dedup logic across its two
  concurrent sources by monkeypatching `scan_subnets`/`discover_mdns` to
  fake async generators (confirming an entry both fake sources yield is
  reported exactly once). Same real/no-hardware-needed verification
  boundary this ecosystem already applies everywhere else, following
  this repo's own existing `verify_*.py` convention (a plain script with
  a `failures` counter and `sys.exit(1)`, not a pytest suite - this repo
  has none).

- New `language/chinese.lng` (简体中文) and `language/japanese.lng` (日本語) -
  full translation of all 85 keys, matching the coverage of the existing
  english/spanish/italian/french/german files. Added to `i18n.py`'s own
  `AVAILABLE_LANGUAGES` list, which the Language menu builds from
  dynamically - no other UI code needed changing. Verified two ways: a
  real `load_language()` call for both new files confirmed all 85 keys
  present with zero gaps against `english.lng`, and a real offscreen Qt
  `MainWindow()` instantiation confirmed both new entries render correctly
  in the actual Language menu alongside the other 5.
- New `README_zho.md` / `README_jpn.md` documentation translations, plus
  the 5 existing README files' language selectors updated to link them.
- Doesn't bump `hydra_suite/__version__` on its own - this project's own
  versioning convention only advances it on a real `build_exe.bat`/`.sh`
  packaged build, not on every source change (see the versioning note
  above).

- New `installer/` - `windows_installer.iss` + `build_installer.bat`
  (Inno Setup, a real Windows installer with Start Menu/uninstall
  entries) and `build_deb.sh` (a real `.deb`, `dpkg-deb`-based). Both
  delegate the actual app build to this project's own existing
  `build_exe.bat`/`.sh`, only adding packaging on top.
- **Not run end-to-end this session** - neither Inno Setup nor
  `dpkg-deb` was available in the environment that wrote them (installing
  new system-wide tooling wasn't done without asking first). What was
  verified: `build_deb.sh` passes a real `bash -n` syntax check, and its
  version-extraction + package-tree-assembly logic was dry-run in
  isolation (a placeholder binary through the real script logic),
  producing the exact expected file tree and a correct `DEBIAN/control`.
  See `installer/README.md`'s own "Verification status" for the honest
  caveat - treat both as written and reasoned through, not yet proven,
  until someone with the right tooling runs one for real.

## [0.1.6] - Ecosystem panels: real charts, card layouts, cross-referenced data (STUDIO 0.2.9 parity)

Direct user feedback after `0.1.5`: the 5 Ecosystem panels were
functionally real but visually and functionally thin - flat tables, no
charts, no way to filter, panels that didn't talk to each other. Same
real data sources throughout, raised to match HYDRA-UMC STUDIO's own
`0.2.9` redesign:

- **`EcosystemTelemetryPanel`** - real charts via `PySide6.QtCharts`
  (already part of the PySide6 dependency this app ships, unused
  anywhere in this app until now): a `QLineSeries` for raw points, a
  `QBarSeries` for aggregated buckets, both dark-themed to match this
  app's own palette. Added a real min/max/avg/count stat row and quick
  time-range preset buttons (5m/1h/6h/24h).
- **`EcosystemServicesPanel`** - grouped by family into a real card grid
  (the same grouping the manifests themselves already carry), with a
  search box, per-family filter buttons, and a total/live/families stat
  row.
- **`AiFamilyStatusPanel`** (new panel, closing a real parity gap - `0.1.5`
  shipped 5 panels, STUDIO's own `0.2.6` shipped 6) - filters the same
  ecosystem-status scan to "Vision AI Node"/"Cognitive AI Node", and
  cross-references `HydraState.ai_hailo` (new property, `models.py`) -
  the SAME server-persisted `settings.aiHailo` field STUDIO's own
  Config > AI/Hailo tab writes, not a SUITE-only concept - so a family
  with real live nodes but its configured Hailo device set to "None"
  surfaces a real, actionable warning banner here too.
- **`AdminClientsPanel`** - admin-first sort, a live "Xm ago" connection
  duration (ticking every second via its own `QTimer`, independent of
  the 5s data poll), role-colored badges, connected/admin-count stats.
- **`AdminLogsPanel`** - a real search box plus tag filter buttons
  extracted client-side from each line's own `[TAG]` prefix (the same
  real convention `AdminLogs.tsx`'s redesign uses).
- **`AdminServerPanel`** - now also shows a real live snapshot from the
  new `HydraConnection.fetch_hydra_info()` (product, uptime,
  controller/robot counts, hostname) above the port-config form.
- i18n: 29 new keys across all 7 `language/*.lng` files.
- Verified for real: a real offscreen Qt session constructing the actual
  `MainWindow` (zero exceptions across all 6 Ecosystem panels), the real
  chart-rendering methods (`_render_line_chart`/`_render_bar_chart`) and
  the card-rebuild methods exercised directly with real sample data (not
  just construction), a real HTTP round-trip proving
  `fetch_hydra_info()` parses a real response, and `HydraState.ai_hailo`
  checked against both a populated and an empty settings tree.

## [0.1.5] - HYDRA-UMC menu becomes a real ecosystem control/visibility surface (STUDIO parity)

- 5 new dockable panels, desktop counterparts to the same-named panels
  added to HYDRA-UMC STUDIO's own web UI this same session:
  `EcosystemServicesPanel` (`GET /api/ecosystem/status` - real manifest
  scan + live TCP/HTTP probe of every sibling HYDRA-UMC-* checkout that
  declares a port; view + manual refresh only, no start/stop - no
  process supervisor exists anywhere in the ecosystem today),
  `EcosystemTelemetryPanel` (raw points or bucketed aggregates against
  HYDRA-UMC-DATALAKE through Server's new `/api/telemetry/*` proxy), and
  3 admin-only panels - `AdminClientsPanel`, `AdminLogsPanel`,
  `AdminServerPanel` - against Server's existing `/api/admin/*` routes,
  the same ones its own `admin-ui/` reference app and STUDIO's new
  `AdminClients.tsx`/`AdminLogs.tsx`/`AdminServer.tsx` already use.
- **`net/client.py`** - `HydraConnection` gained a shared `_request_json()`
  helper and 8 new methods on top of it (`fetch_ecosystem_status`,
  `fetch_telemetry_query`/`fetch_telemetry_aggregate`,
  `fetch_admin_clients`/`fetch_admin_logs`/`fetch_admin_server_config`/
  `save_admin_server_port`/`restart_server`). `login()` now also captures
  `role` from `/api/login`'s own response (`is_admin` property) - same
  field STUDIO's `store.tsx` now reads too - so the 3 admin-only panels
  above only show real data for a genuinely admin session, matching
  Server's own `requireAdmin` gate on those routes rather than just
  surfacing whatever 403 comes back.
- i18n: 70 new keys across all 7 `language/*.lng` files (was 85 keys,
  now 155), every key cross-checked 1:1 against actual `_()` call sites
  in the 5 new panels.
- Verified for real, not just compiled: a real offscreen Qt session
  (`QT_QPA_PLATFORM=offscreen`) constructing the actual `MainWindow` -
  all 5 new panels build with zero exceptions alongside every existing
  one - plus a real HTTP round-trip against a throwaway `http.server`
  stub proving `HydraConnection`'s 2 new fetch methods parse a real
  200 and a real 403 response correctly. `python -m py_compile` on every
  changed file, and every `language/*.lng` file re-parsed to confirm
  identical key sets across all 7 languages.

## [0.1.4] - Removed the hardcoded admin/admin login default

- **`models.py`/`server_browser.py`** - `ServerInfo` and the manual/edit
  connection dialogs no longer pre-fill `admin`/`admin`. Production
  HYDRA-UMC-SERVER instances refuse to seed that source-known account
  now (see that repo's own fail-closed bootstrap changelog entry), so a
  discovered server is never treated as an implicit authorization grant.
  Both dialogs now refuse to add or update a connection with an empty
  username or password.
- `SECURITY.md` documents the real expectation.
- `tools/ci_validate.py` gained `validate_local_markdown_links()`,
  rejecting a relative Markdown link whose target file doesn't exist.
- `CI_VALIDATION=PASS`, `PYTHON_COMPILE=PASS`.

## [0.1.3] - Real-time log viewer with filters

- New `logging_handler.py` bridges Python's own stdlib `logging` (every
  module already does `logging.getLogger(__name__)`) into a Qt signal -
  root logger level raised from the default WARNING to INFO so the
  `.info()` calls already scattered through this codebase actually
  reach it, without also pulling in PySide6/asyncio's own DEBUG-level
  internal noise.
- New "Logs" dock (`ui/panels/logs_panel.py`, tabbed with Cameras by
  default) - level dropdown + text search filter the DISPLAY only, the
  full history stays intact underneath so clearing a filter always
  brings everything back, not just what arrived since the filter
  changed.
- Verified with real `logging.getLogger(...).info/warning/error()` calls
  captured live through the real handler into a real `LogsPanel`
  (offscreen Qt, no display needed): all 3 real levels appeared
  correctly, the ERROR filter correctly hid the other two, clearing the
  filter brought them back, the text search correctly isolated one
  entry, and Clear correctly emptied both the display and the
  underlying history. Real `MainWindow()` instantiation also confirmed
  the new dock and its View-menu toggle wire in without errors.

## [0.1.2]

Builds `0.1.1` and `0.1.2` were bumped automatically by `bump_version.py`
on routine packaged builds; no additional behavior change is on record for
either beyond what's already listed under [0.1.0] below.

## [0.1.0]

Everything below happened while the version was still fixed at the initial
`0.1.0` - no numbered releases existed yet, so it is grouped by topic
rather than by version:

**Initial build**
- Full application built from scratch: network discovery (concurrent subnet
  scan against a real HYDRA-UMC STUDIO server's `GET /api/hydra-info`),
  swarm connections (REST + WebSocket per server via `net/client.py`),
  overview/robot-control/3D-viewport/trajectory panels, Photoshop-style
  dockable workspace (native `QDockWidget`), fullscreen startup with F11
  toggle.
- Forward kinematics ported from HYDRA-UMC STUDIO's TypeScript
  (`kinematics.py`), numerically verified bit-for-bit against the
  TypeScript implementation. Real OpenGL 3.3 core-profile viewport with
  real STL meshes (`render/viewport.py`, `render/mesh.py`).
- A new remote API (`GET /api/hydra-info` + WebSocket `/ws`) was designed
  and added directly to the HYDRA-UMC STUDIO server to support this app -
  see that project's own changelog for the server-side half.

**All 24 robot models + Generic fallback**
- Progressively ported and numerically verified (0.000000mm error against
  the TypeScript reference) all 24 real robot models across the "ur" and
  "quat" kinematic families, plus a primitive-built "Generic" rig. Real
  bugs found and fixed along the way: a GL-context bug in on-demand mesh
  loading (`makeCurrent()`/`doneCurrent()` missing around VAO/VBO
  creation), and the PyInstaller `.exe` bloating to ~280MB from
  `--collect-all PySide6` (fixed by staging only the 4 actually-used Qt
  plugin subfolders, down to ~89-102MB).

**5-language i18n, Cameras panel**
- `hydra_suite/i18n.py` + `language/*.lng` (English/Spanish/Italian/
  French/German), same KEY=Value convention as URTC-FLASHER/URTC-TESTER.
  Cameras panel added (real per-controller camera metadata sync; video
  feed itself an honestly-labeled placeholder, matching STUDIO's own
  `CamerasView.tsx`).

**Reconnaissance pass + live-verified fixes**
- Investigation found SUITE had fallen behind the server's now-mandatory JWT auth
  (WebSocket/REST writes were silently broken against a real server) and
  wasn't handling `"delta"` WebSocket messages. Both fixed and verified
  live against the owner's real server, along with an independently
  discovered `websockets` 1 MiB default message-size limit that was
  closing the connection on the first full-state payload (fixed with
  `max_size=None`). `GET /api/system/metrics` wired into the Overview
  panel. `X-Hydra-Client` header added for server-side per-app access
  control; default credentials moved to `admin`/`admin`.

**Three real bugs found against a real server + full doc sweep**
- Root-caused and fixed: (1) network scan silently rejecting a
  user-renamed server (was matching on a customizable display-name field
  instead of payload shape), (2) other-than-active connections in the
  swarm frozen at "Connecting..." forever regardless of real login
  outcome, (3) the 3D viewport repainting on *every* WebSocket tick for
  *any* robot in the swarm instead of only its own robot (fixed by
  comparing joint state before triggering a repaint). README.md and
  `docs/ROADMAP.md` rewritten to explain current design decisions rather
  than narrate a change history.

**5-language README translations**
- `README_spa.md`/`README_ita.md`/`README_fra.md`/`README_deu.md` added as
  full, faithful translations of the English README, matching the
  URTC-FLASHER/URTC-TESTER documentation pattern; CC BY-SA 4.0 license
  note added for the documentation itself (separate from the GPL-3.0 code
  license).

**Full line-by-line review of all 30 .py files**
- Two further real bugs found and fixed: trajectory points silently wiped
  on every unrelated swarm state tick (data loss), and failed writes
  (`push_state()`) being swallowed silently with no error surfaced to the
  UI, plus a related bug where a failed write was incorrectly marked as
  "delivered" and could never be retried.

**Known-issues sweep + real mDNS**
- Fixed a duplicate-host scan when two local IPv4 addresses share a /24,
  and an Overview panel that rebuilt its entire table on every unrelated
  state tick. Real mDNS discovery implemented with `zeroconf`
  (`discover_mdns()`, merged concurrently with the existing subnet scan
  in `discover_servers()`), verified end-to-end against a real published
  `_hydra._tcp` service.

## Earlier history

### License

This file is documentation and, like README.md and its translations, is
available under CC BY-SA 4.0 (see README.md's "License and Copyright
Notices" section).
