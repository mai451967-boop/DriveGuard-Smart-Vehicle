#include <Wire.h>
#include <LiquidCrystal_I2C.h>
#include <DHT.h>
#include <Servo.h>

#define DHTPIN 2
#define DHTTYPE DHT11
#define MOTOR_IN1 3
#define MOTOR_IN2 4
#define BUZZER_PIN 5
#define LED_RED 6
#define FAN_IN3 7
#define SERVO_PIN 8
#define LED_YELLOW 9
#define LED_GREEN 10
#define GAS_PIN A0

LiquidCrystal_I2C lcd(0x27, 16, 2);
DHT dht(DHTPIN, DHTTYPE);
Servo windowServo;

bool carStarted = false;
bool aiAlert = false;
unsigned long alertTimer = 0;
unsigned long lastSendTime = 0;

void setup() {
  Serial.begin(9600);
  
  pinMode(MOTOR_IN1, OUTPUT);
  pinMode(MOTOR_IN2, OUTPUT);
  pinMode(BUZZER_PIN, OUTPUT);
  pinMode(LED_RED, OUTPUT);
  pinMode(FAN_IN3, OUTPUT);
  pinMode(LED_YELLOW, OUTPUT);
  pinMode(LED_GREEN, OUTPUT);

  dht.begin();
  windowServo.attach(SERVO_PIN);
  windowServo.write(0);

  lcd.init();
  lcd.backlight();
  lcd.setCursor(0, 0);
  lcd.print(F("DriveGuard"));
  lcd.setCursor(0, 1);
  lcd.print(F("System Locked"));

  setLights(HIGH, LOW, LOW);
  stopCar();
  digitalWrite(FAN_IN3, LOW);
  digitalWrite(BUZZER_PIN, LOW);
}

void loop() {
  if (Serial.available() > 0) {
    String cmd = Serial.readStringUntil('\n');
    cmd.trim();

    if (cmd == "START") {
      carStarted = true;
      lcd.clear();
    } else if (cmd == "STOP") {
      carStarted = false;
      stopCar();
      digitalWrite(FAN_IN3, LOW);
      digitalWrite(BUZZER_PIN, LOW);
      windowServo.write(0);
      setLights(HIGH, LOW, LOW);
      lcd.clear();
      lcd.setCursor(0, 0);
      lcd.print(F("DriveGuard"));
      lcd.setCursor(0, 1);
      lcd.print(F("System Locked"));
    } else if (cmd == "ALERT") {
      aiAlert = true;
      alertTimer = millis();
    }
  }

  if (aiAlert && (millis() - alertTimer > 2500)) {
    aiAlert = false;
  }

  float temp = dht.readTemperature();
  if (isnan(temp)) temp = 22.0;
  int gasVal = analogRead(GAS_PIN);
  int batteryPct = 95;

  String fanStatus = "OFF";
  String windowStatus = "CLOSED";

  if (carStarted) {
    startCar();

    bool gasDanger = (gasVal > 300);
    bool tempHigh = (temp > 26.0);
    bool tempWarn = (temp >= 24.0 && temp <= 26.0);

    if (tempHigh) {
      digitalWrite(FAN_IN3, HIGH);
      fanStatus = "ON";
    } else {
      digitalWrite(FAN_IN3, LOW);
      fanStatus = "OFF";
    }

    if (gasDanger) {
      windowServo.write(90);
      windowStatus = "OPEN";
    } else {
      windowServo.write(0);
      windowStatus = "CLOSED";
    }

    if (gasDanger || tempHigh || aiAlert) {
      setLights(HIGH, LOW, LOW);
      digitalWrite(BUZZER_PIN, HIGH);
    } else if (tempWarn) {
      setLights(LOW, HIGH, LOW);
      digitalWrite(BUZZER_PIN, LOW);
    } else {
      setLights(LOW, LOW, HIGH);
      digitalWrite(BUZZER_PIN, LOW);
    }

    lcd.setCursor(0, 0);
    lcd.print(F("T:"));
    lcd.print((int)temp);
    lcd.print(F("C  G:"));
    lcd.print(gasVal);
    lcd.print(F("   "));

    lcd.setCursor(0, 1);
    if (gasDanger) lcd.print(F("GAS! WIN:OPEN   "));
    else if (tempHigh) lcd.print(F("HOT! FAN:ON     "));
    else if (aiAlert) lcd.print(F("DRIVER ALERT!   "));
    else if (tempWarn) lcd.print(F("TEMP WARNING!   "));
    else lcd.print(F("STATUS: SAFE    "));
  }

  if (millis() - lastSendTime >= 500) {
    lastSendTime = millis();
    Serial.print("DATA,");
    Serial.print(temp, 1);
    Serial.print(",");
    Serial.print(gasVal);
    Serial.print(",");
    Serial.print(batteryPct);
    Serial.print(",");
    Serial.print(fanStatus);
    Serial.print(",");
    Serial.print(windowStatus);
    Serial.print(",");
    Serial.println(carStarted ? "UNLOCKED" : "LOCKED");
  }
}

void setLights(int r, int y, int g) {
  digitalWrite(LED_RED, r);
  digitalWrite(LED_YELLOW, y);
  digitalWrite(LED_GREEN, g);
}

void startCar() {
  digitalWrite(MOTOR_IN1, HIGH);
  digitalWrite(MOTOR_IN2, LOW);
}

void stopCar() {
  digitalWrite(MOTOR_IN1, LOW);
  digitalWrite(MOTOR_IN2, LOW);
}
