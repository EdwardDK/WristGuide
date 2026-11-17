# Identify the XIAO's onboard sensor axes

This sketch is for the **XIAO nRF52840 Sense** and its onboard LSM6DS3 IMU.
It does not read the external hand sensor, classify wrist movement, or save data.

1. Open `device_tests/axis_check/axis_check.ino` in Arduino IDE.
2. Use the same board configuration and Seeed LSM6DS3 library as the wrist detection sketch.
3. Connect the XIAO by USB, select its port, and upload.
4. Open Serial Monitor at **115200 baud**. Close any Python program using the port.

The sketch guides you through three positions and labels every reading itself.
Each reading averages 50 samples over approximately one second.
Use a level table and a nonconductive support for edge positions. Hold the board
still, avoiding strain on the USB cable. Do not attach it to your arm yet.

Follow the position printed in Serial Monitor, then type **s** in its message
box and click **Send**. Any line-ending setting works. The sketch waits two
seconds and captures three readings. Keep holding the same position until it
prints `POSITION ACCEPTED` and prompts for the next one:

- **Pose A:** board flat, USB connector/component side up, USB pointing away from you.
- **Pose B:** board vertical, component side facing you, USB pointing straight upward.
- **Pose C:** board vertical, component side facing you, USB pointing to your right.

Here "component side" means the side carrying the USB connector body. Positions
B and C turn the board within the vertical plane, keeping that side facing you.
If a position is not accepted, adjust the board and send **s** again. After all
three are accepted, copy the labeled output into the chat. Send **r** to restart.

For example, `UP is +X` means the sensor's positive X direction points upward.
`UP is -X` means its negative X direction points upward. Flip a pose to check
that the sign reverses. `WAIT` means the readings were unstable or inconsistent
with resting gravity; `TILTED` means no axis is sufficiently vertical.

No manual labeling is needed. Labels describe the requested positions; they are
accurate only if you follow the prompts. The sensor cannot verify which way the
USB connector is facing. Distinct axes are required for the three positions.

Uploading this sketch replaces the currently running program on the XIAO.
Upload the collection or wrist detection sketch again when finished.
