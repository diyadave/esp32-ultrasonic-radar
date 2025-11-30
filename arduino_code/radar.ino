#include <Arduino.h>
#include <ESP32Servo.h>
#include <LiquidCrystal_I2C.h>

#define TRIG 5
#define ECHO 18
#define ALERT_PIN 14
#define SERVO_PIN 13

Servo radarServo;
LiquidCrystal_I2C lcd(0x27, 16, 2);

int angle = 0;
bool sweepForward = true;

void setup() {
  Serial.begin(9600);

  pinMode(TRIG, OUTPUT);
  pinMode(ECHO, INPUT);
  pinMode(ALERT_PIN, OUTPUT);

  radarServo.attach(SERVO_PIN);
  radarServo.write(0);

  lcd.init();
  lcd.backlight();
  lcd.setCursor(0, 0);
  lcd.print("Radar Ready!");
}

long getDistance() {
  digitalWrite(TRIG, LOW);
  delayMicroseconds(5);
  digitalWrite(TRIG, HIGH);
  delayMicroseconds(10);
  digitalWrite(TRIG, LOW);

  long duration = pulseIn(ECHO, HIGH);
  long distance = duration * 0.034 / 2;

  return distance;
}

void loop() {

  long distance = getDistance();

  // LCD Update
  lcd.clear();
  lcd.setCursor(0, 0);
  lcd.print("Angle:");
  lcd.print(angle);

  lcd.setCursor(0, 1);
  lcd.print("Dist:");
  lcd.print(distance);
  lcd.print("cm");

  // Buzzer + gate logic
  if (distance > 0 && distance < 20) {
    digitalWrite(ALERT_PIN, HIGH);
  } else {
    digitalWrite(ALERT_PIN, LOW);
  }

  // Send radar data to Processing
  Serial.print(angle);
  Serial.print(",");
  Serial.println(distance);

  // Sweep the servo slowly
  radarServo.write(angle);

  if (sweepForward) {
    angle++;
    if (angle >= 180) sweepForward = false;
  } else {
    angle--;
    if (angle <= 0) sweepForward = true;
  }

  delay(20);  // slow speed — change to 10 or 30 for speed
}
