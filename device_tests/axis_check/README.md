# Identify the XIAO's onboard sensor axes

This sketch is for the **XIAO nRF52840 Sense** and its onboard LSM6DS3 IMU.
It does not read the external hand sensor, classify wrist movement, or save data.

1. Open `device_tests/axis_check/axis_check.ino` in Arduino IDE.
2. Use the same board configuration and Seeed LSM6DS3 library as the wrist detection sketch.
3. Connect the XIAO by USB, select its port, and upload.
4. Open Serial Monitor at **115200 baud**. Close any Python program using the port.

The sketch prints approximately one line per second, averaging 50 readings.
Use a level table and a nonconductive support for edge positions. Hold the board
still, avoiding strain on the USB cable. Do not attach it to your arm yet.

Record these three poses. After each change, wait two seconds, then copy three
consecutive lines that say `UP is ...`:

- **Pose A:** board flat, USB connector/component side up. Describe where the USB connector points.
- **Pose B:** USB connector end pointing straight upward; board standing vertically.
- **Pose C:** one long edge upward; describe which edge using its printed pin labels.

For example, `UP is +X` means the sensor's positive X direction points upward.
`UP is -X` means its negative X direction points upward. Flip a pose to check
that the sign reverses. `WAIT` means the readings were unstable or inconsistent
with resting gravity; `TILTED` means no axis is sufficiently vertical.

Paste your output with the pose description for each group. Readings alone do
not identify directions relative to the USB connector or pin labels.

Uploading this sketch replaces the currently running program on the XIAO.
Upload the collection or wrist detection sketch again when finished.
