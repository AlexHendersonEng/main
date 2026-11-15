#include <Adafruit_BNO08x.h>
#include <Arduino.h>
#include <Wire.h>

#define SDA_PIN 21
#define SCL_PIN 22
#define BNO_ADDRESS 0x4B

Adafruit_BNO08x bno08x(-1);
sh2_SensorValue_t sensorValue;

// Enable both sensors
void enableSensors() {
  bool accelOK = bno08x.enableReport(SH2_ACCELEROMETER, 100000);

  bool gyroOK = bno08x.enableReport(SH2_GYROSCOPE_CALIBRATED, 100000);

  Serial.print("Accelerometer: ");
  Serial.println(accelOK ? "Enabled" : "FAILED");

  Serial.print("Gyroscope: ");
  Serial.println(gyroOK ? "Enabled" : "FAILED");
}

void setup() {
  Serial.begin(115200);
  delay(1500);

  Serial.println("\nStarting ESP32...");

  Wire.begin(SDA_PIN, SCL_PIN);
  Wire.setClock(100000);

  delay(500);

  Serial.println("Initialising BNO085...");

  if (!bno08x.begin_I2C(BNO_ADDRESS, &Wire)) {
    Serial.println("ERROR: BNO085 not detected!");

    while (true) {
      delay(1000);
    }
  }

  Serial.println("BNO085 connected!");

  enableSensors();

  Serial.println("\nReading accelerometer and gyroscope...\n");
}

void loop() {
  static float ax = 0, ay = 0, az = 0;
  static float gx = 0, gy = 0, gz = 0;

  static bool gotAccel = false;
  static bool gotGyro = false;

  if (bno08x.wasReset()) {
    Serial.println("\nWARNING: Sensor reset!");
    enableSensors();
  }

  if (bno08x.getSensorEvent(&sensorValue)) {
    switch (sensorValue.sensorId) {
      case SH2_ACCELEROMETER:
        ax = sensorValue.un.accelerometer.x;
        ay = sensorValue.un.accelerometer.y;
        az = sensorValue.un.accelerometer.z;
        gotAccel = true;
        break;

      case SH2_GYROSCOPE_CALIBRATED:
        gx = sensorValue.un.gyroscope.x;
        gy = sensorValue.un.gyroscope.y;
        gz = sensorValue.un.gyroscope.z;
        gotGyro = true;
        break;
    }
  }

  // Print once both sensors have supplied readings
  if (gotAccel && gotGyro) {
    Serial.printf(
        "ACC [X:%6.2f Y:%6.2f Z:%6.2f] m/s² | GYRO [X:%6.3f Y:%6.3f Z:%6.3f] "
        "rad/s\n",
        ax, ay, az, gx, gy, gz);

    gotAccel = false;
    gotGyro = false;
  }
}
