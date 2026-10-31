
#include <Wire.h>
#include <LSM6DS3.h>
#include <Adafruit_LSM6DSOX.h>
#include <Adafruit_Sensor.h>
LSM6DS3 forearmIMU(I2C_MODE, 0x6A);
Adafruit_LSM6DSOX handIMU;
const int FLEXION_SIGN = 1;
const float THRESHOLD = 12.0;
const float FILTER_ALPHA = 0.20;

float neutralAngle = 0;
float filteredAngle = 0;

int previousState = 99;
float getPitch(float ax, float az) {
  return atan2(ax, az) * 180.0 / PI;
}
float readForearm() {
  float ax = forearmIMU.readFloatAccelX();
  float az = forearmIMU.readFloatAccelZ();

  return getPitch(ax, az);
}
float readHand() {
  sensors_event_t accel, gyro, temp;

  handIMU.getEvent(&accel, &gyro, &temp);

  return getPitch(
    accel.acceleration.x,
    accel.acceleration.z
  );
}
void outputState(int state) {
  if (state == previousState) return;

  if (state == 1) {
    Serial.println("FLEXION");
  }
  else if (state == -1) {
    Serial.println("EXTENSION");
  }
  else {
    Serial.println("NEUTRAL");
  }

  previousState = state;
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  if (forearmIMU.begin() != 0) {
    Serial.println("FOREARM IMU ERROR");
    while (1) delay(100);
  }
  Wire.begin();

  if (!handIMU.begin_I2C(0x6A, &Wire)) {
    Serial.println("HAND IMU ERROR");
    while (1) delay(100);
  }

  Serial.println("KEEP WRIST STRAIGHT");
  delay(2000);
  const int samples = 200;
  float total = 0;

  for (int i = 0; i < samples; i++) {
    float forearm = readForearm();
    float hand = readHand();

    total += (hand - forearm);

    delay(10);
  }

  neutralAngle = total / samples;

  Serial.println("NEUTRAL");
  previousState = 0;
}

void loop() {

  float forearm = readForearm();
  float hand = readHand();
  float relativeAngle = hand - forearm;
  float angle = (relativeAngle - neutralAngle)
                * FLEXION_SIGN;
  filteredAngle =
    FILTER_ALPHA * angle +
    (1.0 - FILTER_ALPHA) * filteredAngle;
  int state = 0;

  if (filteredAngle > THRESHOLD) {
    state = 1;
  }
  else if (filteredAngle < -THRESHOLD) {
    state = -1;
  }

  outputState(state);

  delay(20);
}
