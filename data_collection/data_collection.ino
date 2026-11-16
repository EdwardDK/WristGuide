#include <Wire.h>
#include <LSM6DS3.h>
#include <Adafruit_LSM6DSOX.h>
#include <Adafruit_Sensor.h>

// Same sensor setup as device_tests/wrist_detection/wrist_detection.ino; use this sketch for data collection.
LSM6DS3 forearmIMU(I2C_MODE, 0x6A);
Adafruit_LSM6DSOX handIMU;
uint32_t nextSample = 0;

void setup() {
  Serial.begin(115200);
  delay(1500);
  if (forearmIMU.begin() != 0) {
    Serial.println("ERROR: FOREARM IMU");
    while (true) delay(100);
  }
  Wire.begin();
  if (!handIMU.begin_I2C(0x6A, &Wire)) {
    Serial.println("ERROR: HAND IMU");
    while (true) delay(100);
  }
  handIMU.setAccelRange(LSM6DS_ACCEL_RANGE_4_G);
  handIMU.setGyroRange(LSM6DS_GYRO_RANGE_2000_DPS);
  handIMU.setAccelDataRate(LSM6DS_RATE_104_HZ);
  handIMU.setGyroDataRate(LSM6DS_RATE_104_HZ);
  nextSample = micros();
}

void loop() {
  uint32_t now = micros();
  if ((int32_t)(now - nextSample) < 0) return;
  nextSample = now + 20000;  // Target 50 samples/second.

  sensors_event_t accel, gyro, temp;
  handIMU.getEvent(&accel, &gyro, &temp);
  float values[] = {
    forearmIMU.readFloatAccelX(),
    forearmIMU.readFloatAccelY(),
    forearmIMU.readFloatAccelZ(),
    forearmIMU.readFloatGyroX(),
    forearmIMU.readFloatGyroY(),
    forearmIMU.readFloatGyroZ(),
    accel.acceleration.x / 9.80665f,
    accel.acceleration.y / 9.80665f,
    accel.acceleration.z / 9.80665f,
    gyro.gyro.x * 180.0f / PI,
    gyro.gyro.y * 180.0f / PI,
    gyro.gyro.z * 180.0f / PI
  };
  Serial.print("DATA,");
  Serial.print(now);
  for (float value : values) {
    Serial.print(',');
    Serial.print(value, 5);
  }
  Serial.println();
}
