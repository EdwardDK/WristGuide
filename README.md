# Haptici

Wrist rehabilitation prototype with movement sensing, exercise data collection,
and a separate vibration motor test.

| File or folder | Purpose |
| --- | --- |
| `3d_models/` | Forearm Blender model and its `.blend1` backup. |
| `device_tests/axis_check/axis_check.ino` | Identifies the onboard sensor axes before mounting the XIAO. |
| `device_tests/wrist_detection/wrist_detection.ino` | Checks wrist sensing on the board by detecting flexion, extension, or neutral. |
| `device_tests/simulation/wrist_monitor.py` | Displays the board's movement labels on your computer. |
| `data_collection/data_collection.ino` | Runs on the board and sends raw readings from both sensors. |
| `data_collection/collect_data.py` | Saves manually labeled exercise trials on your computer. |
| `device_tests/haptic_test/haptic_test.ino` | Runs a repeating vibration motor test on the board. |
| `tests/` | Automated checks for the recorder; these do not run on the board. |

`device_tests/` contains manual hardware checks that you upload to your board.
`tests/` checks the Python recorder on your computer with simulated sensor data:
reading samples, saving trials, resuming counts, enforcing targets, and handling
stream errors. It requires no connected board.

Upload one Arduino sketch at a time. Each `.ino` file is in a matching folder so
it can be opened in the Arduino IDE. Movement detection, data collection, and the
vibration test are separate programs. Vibration does not yet respond to movement.

## Collect exercise data

Upload `data_collection/data_collection.ino`, close Arduino Serial Monitor, then
run these commands from the repository root:

```powershell
py -m pip install -r requirements.txt
py data_collection/collect_data.py --port COM11 --participant P001 --session S001
```

Change COM11 to your board's port. The recorder targets 50 saved repetitions each
of correct flexion, wrong flexion, correct extension, and wrong extension. You
choose the label and save or discard each trial. Reuse the same participant and
session IDs to resume. Saved recordings stay in the root `data/` folder and are
excluded from Git.

See [data collection instructions](data_collection/README.md) for details.

## Display wrist movement

Upload `device_tests/wrist_detection/wrist_detection.ino`. Keep your wrist straight during
startup calibration. Set `PORT` in `device_tests/simulation/wrist_monitor.py` to your board's port, then run:

```powershell
py device_tests/simulation/wrist_monitor.py
```

Install the Python requirements first. Close the recorder and Arduino Serial
Monitor before starting the display; only one program can use the port at a time.

## Check the recorder

```powershell
py -m unittest discover -s tests -v
```

These checks use simulated sensor data. The firmware and actual readings still
need validation on your board.
