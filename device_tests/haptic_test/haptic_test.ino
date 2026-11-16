#include <Wire.h>
#include <Adafruit_DRV2605.h>

Adafruit_DRV2605 haptic;

void setup() {
  Serial.begin(115200);
  delay(1500);

  Wire.begin();

  if (!haptic.begin(&Wire)) {
    Serial.println("Driver not found. Check power and SDA/SCL.");
    while (true) {
      delay(100);
    }
  }

  haptic.useERM();
  haptic.selectLibrary(1);
  haptic.setMode(DRV2605_MODE_INTTRIG);

  Serial.println("Ready: a short vibration every 2 seconds.");
  delay(5000);
}
void loop() {
  haptic.setMode(DRV2605_MODE_REALTIME);

  Serial.println("Motor ON");
  haptic.setRealtimeValue(80);
  delay(700);

  haptic.setRealtimeValue(0);
  Serial.println("Motor OFF");
  delay(2000);
}
