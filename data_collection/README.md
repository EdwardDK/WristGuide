# Wrist rehabilitation trial collection

Collect **50 saved repetitions per class**, for 200 trials per participant/session:

| Menu | Movement | Form | Target |
| --- | --- | --- | --- |
| 1 | Flexion | Correct | 50 |
| 2 | Flexion | Wrong | 50 |
| 3 | Extension | Correct | 50 |
| 4 | Extension | Wrong | 50 |

One trial is one complete repetition within a recording window. The recorder does
not automatically count movements within that window or judge exercise quality.
You supply the label and confirm whether to keep each recording.

## Hardware setup

Upload `data_collection/data_collection.ino` using the board configuration and
libraries used by `device_tests/wrist_detection/wrist_detection.ino`: Seeed LSM6DS3, Adafruit LSM6DS, and Adafruit
Unified Sensor. It reads the onboard forearm IMU and external hand IMU with the
existing wiring. This sketch streams raw data; upload `device_tests/wrist_detection/wrist_detection.ino` again to
use the movement display in `device_tests/simulation/wrist_monitor.py`.

Close Arduino Serial Monitor and `device_tests/simulation/wrist_monitor.py` before opening the recorder.

## Record and resume

From the repository root:

```powershell
py -m pip install -r requirements.txt
py data_collection/collect_data.py --port COM11 --participant P001 --session S001
```

Change COM11 to your board's port. Use anonymous participant IDs. Keep the same
participant, session, and output directory to resume your saved counts. Use a new
session ID to start a separate set. Always pass an explicit session ID when you
want to resume later; the default is generated from the current date and time.

Choose a class, prepare your position, then start the countdown. Perform one
repetition, starting and ending in neutral, during the default five-second window.
Enter `y` to save it; discarded recordings do not increase your count. The menu
shows each class's progress and prevents recording beyond the target. Quit with
`q` and resume later using the same command.

Optional settings:

```powershell
py data_collection/collect_data.py --port COM11 --participant P001 --session S001 --seconds 8 --target 50
```

Adjust `--seconds` to fit a single repetition. `--target` changes the per-class
goal. `--output` chooses a different data folder; `--baud` defaults to 115200.

## Saved data

Each accepted trial has a separate CSV under `data/` at the repository root
(the same location as before the folder reorganization):

```text
data/
  flexion/correct/
  flexion/wrong/
  extension/correct/
  extension/wrong/
```

Rows include elapsed sensor time, the device microsecond timestamp, all three
accelerometer axes in g and gyroscope axes in degrees/second from each sensor,
and participant/session/trial/label/start-time metadata. Sampling targets 50 Hz;
reads are sequential, and actual timing is preserved. There is no neutral-angle
subtraction or automatic classification in this data stream.

Previously saved trials survive quitting or a connection error. Malformed data
and interrupted streams are rejected. Counts use valid saved trials for the chosen
participant/session, so another participant's recordings do not fill your quota.
Do not run two recorders for the same participant/session at once.

The default `data/` directory is ignored by Git. Add your own ignore rule before
using a custom output directory inside the repository.

## Consistent labels

Agree with your project supervisor on what qualifies as correct and wrong form.
Record the intended movement even when its execution is wrong, and separately
document the error types used. Keep sensor placement and axis orientation
consistent across trials. Keep complete trials together when splitting future
training and evaluation data, ideally by participant or session.

These four classes do not include rest or unrelated movements. The code does not
train a model or connect movement assessment to vibration feedback.

## Verification

```powershell
py -m unittest discover -s tests -v
```

These tests simulate serial data. Verify sensor readings and sampling on your
actual board before relying on recordings.
