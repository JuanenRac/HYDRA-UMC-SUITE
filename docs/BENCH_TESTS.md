# Bench tests

Every test below is **not executed**. The windows, the build scripts and the tester are covered by tests that read the files or use a fake transport; the packaged program has not been built and run, and no test has talked to a real board or a game controller. Write a result only after a person ran the step.

## What the software already covers (no hardware needed)

- `tests/verify_build_scripts.py` reads the packaging scripts (it does not run them) and checks that the images folder and the icon are included.
- The unit tests cover the tester with a fake transport.

## Setup

- A Windows PC with the build tools, a Robot Controller or URTC head board on a CAN adapter on a bench supply with its actuators disconnected.

## Steps

| # | Step | Expected result | Result |
|---|------|-----------------|--------|
| 1 | Build the program with the packaging script and start it from an empty folder. | It starts, shows its images and the icon in the title bar and the task bar, and every QML plugin loads. Record any missing plugin. | not executed |
| 2 | In the tester, ask the real board for its firmware version. | The version of the board is shown; with the board off, no version is reported. The self-test and the F-RAM erase of the tester are simulated and say so on screen: they prove nothing about a board. | not executed |
| 3 | In the flasher, erase the F-RAM of the real board. | The memory reads back cleared; with the board off, the program reports no transport instead of success. | not executed |
| 4 | Unplug the adapter during each of the steps above. | The tool reports the loss and does not leave a command pending. | not executed |

## What this bench cannot show

Different controllers (dead zones, button layouts) and different Windows versions; list the ones used with every result.
