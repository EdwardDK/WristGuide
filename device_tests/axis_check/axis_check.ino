#include <LSM6DS3.h>
#include <math.h>

// XIAO nRF52840 Sense onboard IMU only; no external sensor required.
LSM6DS3 onboardIMU(I2C_MODE, 0x6A);

void setup() {
  Serial.begin(115200);
  while (!Serial) delay(10);

  if (onboardIMU.begin() != 0) {
    Serial.println("ERROR: onboard IMU not found. Check board selection and sensor library.");
    while (true) delay(100);
  }

  Serial.println("XIAO ONBOARD AXIS CHECK | acceleration in g");
  Serial.println("Hold the board STILL. Place one face/edge flat on a level table.");
  Serial.println("Describe the pose when sharing output: USB direction and which side faces up.");
  Serial.println("An axis near +1 points UP; near -1 its positive direction points DOWN.");
  Serial.println("Wait 2 seconds after repositioning, then copy 3 consecutive lines.");
  delay(1500);
}

void loop() {
  const int samples = 50;
  float total[3] = {0, 0, 0};
  float minimum[3] = {100, 100, 100};
  float maximum[3] = {-100, -100, -100};

  for (int i = 0; i < samples; i++) {
    float reading[3] = {
      onboardIMU.readFloatAccelX(),
      onboardIMU.readFloatAccelY(),
      onboardIMU.readFloatAccelZ()
    };
    for (int axis = 0; axis < 3; axis++) {
      if (!isfinite(reading[axis])) {
        Serial.println("ERROR: invalid accelerometer reading.");
        delay(1000);
        return;
      }
      total[axis] += reading[axis];
      if (reading[axis] < minimum[axis]) minimum[axis] = reading[axis];
      if (reading[axis] > maximum[axis]) maximum[axis] = reading[axis];
    }
    delay(20);
  }

  float average[3];
  bool steady = true;
  int dominant = 0;
  for (int axis = 0; axis < 3; axis++) {
    average[axis] = total[axis] / samples;
    if (maximum[axis] - minimum[axis] > 0.15f) steady = false;
    if (fabs(average[axis]) > fabs(average[dominant])) dominant = axis;
  }

  Serial.print("X="); Serial.print(average[0], 3);
  Serial.print(" g | Y="); Serial.print(average[1], 3);
  Serial.print(" g | Z="); Serial.print(average[2], 3);
  Serial.print(" g | ");

  float magnitude = sqrt(average[0] * average[0] + average[1] * average[1]
                         + average[2] * average[2]);
  bool aligned = fabs(average[dominant]) > 0.85f;
  for (int axis = 0; axis < 3; axis++) {
    if (axis != dominant && fabs(average[axis]) > 0.25f) aligned = false;
  }

  if (!steady || magnitude < 0.8f || magnitude > 1.2f) {
    Serial.println("WAIT: hold still; do not use this line to map axes.");
  } else if (!aligned) {
    Serial.println("TILTED: place one face/edge flat to identify an axis.");
  } else {
    Serial.print("UP is ");
    Serial.print(average[dominant] > 0 ? '+' : '-');
    Serial.println("XYZ"[dominant]);
  }
}
