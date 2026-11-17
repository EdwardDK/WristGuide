#include <LSM6DS3.h>
#include <math.h>

// XIAO nRF52840 Sense onboard IMU only; no external sensor required.
LSM6DS3 onboardIMU(I2C_MODE, 0x6A);

const char *poseLabels[] = {
  "A | flat, components UP, USB pointing AWAY from you",
  "B | vertical, components facing YOU, USB pointing UP",
  "C | vertical, components facing YOU, USB pointing RIGHT"
};
int pose = 0;
int mappedAxes[3] = {0, 0, 0};

void promptPose() {
  Serial.println();
  Serial.print("POSITION ");
  Serial.println(poseLabels[pose]);
  Serial.println("Keep it STILL in this position, then type s and click Send.");
}

void setup() {
  Serial.begin(115200);
  while (!Serial) delay(10);

  if (onboardIMU.begin() != 0) {
    Serial.println("ERROR: onboard IMU not found. Check board selection and sensor library.");
    while (true) delay(100);
  }

  Serial.println("XIAO ONBOARD AXIS CHECK | acceleration in g");
  Serial.println("Follow each position prompt. Readings will be labeled automatically.");
  Serial.println("Components means the side with the USB connector body.");
  Serial.println("The labels assume you follow the prompts; the sensor cannot verify the USB direction.");
  Serial.println("An axis near +1 points UP; near -1 its positive direction points DOWN.");
  promptPose();
}

int measurePose() {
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
        return 0;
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

  Serial.print(poseLabels[pose]);
  Serial.print(" | X="); Serial.print(average[0], 3);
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
    return 0;
  } else if (!aligned) {
    Serial.println("TILTED: place one face/edge flat to identify an axis.");
    return 0;
  } else {
    Serial.print("UP is ");
    Serial.print(average[dominant] > 0 ? '+' : '-');
    Serial.println("XYZ"[dominant]);
    return (average[dominant] > 0 ? 1 : -1) * (dominant + 1);
  }
}

void loop() {
  if (!Serial.available()) {
    delay(10);
    return;
  }
  char command = Serial.read();
  if (command == 'r' || command == 'R') {
    pose = 0;
    promptPose();
    return;
  }
  if (pose >= 3 || (command != 's' && command != 'S')) return;
  while (Serial.available()) Serial.read();

  Serial.println("Settling for 2 seconds. Keep holding this position...");
  delay(2000);
  int direction = 0;
  for (int line = 0; line < 3; line++) {
    int result = measurePose();
    if (result == 0 || (line > 0 && result != direction)) {
      Serial.println("POSITION NOT ACCEPTED: adjust, hold still, then send s to retry.");
      return;
    }
    direction = result;
  }
  for (int previous = 0; previous < pose; previous++) {
    if (abs(mappedAxes[previous]) == abs(direction)) {
      Serial.println("POSITION NOT ACCEPTED: same axis as an earlier position. Check the prompt and send s again.");
      return;
    }
  }
  mappedAxes[pose] = direction;
  Serial.println("POSITION ACCEPTED");
  pose++;
  if (pose < 3) {
    promptPose();
  } else {
    Serial.println("DONE: copy the labeled A, B, and C readings into the chat.");
    Serial.println("Send r to restart all three positions.");
  }
}
