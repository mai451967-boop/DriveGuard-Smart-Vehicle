#include <Wire.h>
#include <LiquidCrystal_I2C.h>
#include <DHT.h>
#include <Servo.h>

LiquidCrystal_I2C lcd(0x27, 16, 2);
#define DHTPIN 2
#define DHTTYPE DHT11
DHT dht(DHTPIN, DHTTYPE);
Servo windowServo;


const int MQ2_PIN = A0;
const int BUZZER_PIN = 5;
const int RED_LED = 6;
const int YELLOW_LED = 9;
const int GREEN_LED = 10;
const int SERVO_PIN = 8;

const int MOTOR_IN1 = 3;
const int MOTOR_IN2 = 4;
const int FAN_IN3 = 7;


const float TEMP_THRESHOLD = 25.0;
const int GAS_THRESHOLD = 300;


bool vehicleStarted = false;
bool manualFan = false;
bool manualWindow = false;
bool muteMode = false;
bool simGasMode = false;

int lastServoAngle = -1;
float currentTemp = 25.0;
int currentGas = 180;


unsigned long alertTimer = 0;
unsigned long lastSensorRead = 0;
unsigned long lastSerialSend = 0;

void setup() {
  Serial.begin(9600);
  lcd.init();
  lcd.backlight();
  dht.begin();
  
  windowServo.attach(SERVO_PIN);
  moveServoSafe(5);

  pinMode(BUZZER_PIN, OUTPUT);
  pinMode(RED_LED, OUTPUT);
  pinMode(YELLOW_LED, OUTPUT);
  pinMode(GREEN_LED, OUTPUT);
  pinMode(MOTOR_IN1, OUTPUT);
  pinMode(MOTOR_IN2, OUTPUT);
  pinMode(FAN_IN3, OUTPUT);

  showLockedScreen();
}

void showLockedScreen() {
  setLeds(HIGH, LOW, LOW);
  digitalWrite(MOTOR_IN1, LOW);
  digitalWrite(MOTOR_IN2, LOW);
  digitalWrite(FAN_IN3, LOW);
  digitalWrite(BUZZER_PIN, LOW);
  moveServoSafe(5);
  lcd.clear();
  lcd.setCursor(0, 0);
  lcd.print("DriveGuard Sys");
  lcd.setCursor(0, 1);
  lcd.print("LOCKED! Login...");
}

void loop() {
  unsigned long currentMillis = millis();

  
  while (Serial.available() > 0) {
    String cmd = Serial.readStringUntil('\n');
    cmd.trim();

    if (cmd == "START") {
      vehicleStarted = true;
      lcd.clear();
    } else if (cmd == "STOP") {
      vehicleStarted = false;
      manualFan = false;
      manualWindow = false;
      simGasMode = false;
      alertTimer = 0;
      showLockedScreen();
    } else if (cmd == "ALERT" && !muteMode) {
      alertTimer = currentMillis; 
    } else if (cmd == "FAN_ON") {
      manualFan = true;
    } else if (cmd == "FAN_OFF") {
      manualFan = false;
    } else if (cmd == "WIN_OPEN") {
      manualWindow = true;
    } else if (cmd == "WIN_CLOSE") {
      manualWindow = false;
    } else if (cmd == "MUTE_ON") {
      muteMode = true;
      alertTimer = 0;
    } else if (cmd == "MUTE_OFF") {
      muteMode = false;
    } else if (cmd == "SIM_GAS_ON") {
      simGasMode = true;
    } else if (cmd == "SIM_GAS_OFF") {
      simGasMode = false;
    }
  }
  if (!vehicleStarted) {
    setLeds(HIGH, LOW, LOW);
    digitalWrite(MOTOR_IN1, LOW);
    digitalWrite(MOTOR_IN2, LOW);
    digitalWrite(FAN_IN3, LOW);
    digitalWrite(BUZZER_PIN, LOW);
    moveServoSafe(5);
    return;
  }


  digitalWrite(MOTOR_IN1, HIGH);
  digitalWrite(MOTOR_IN2, LOW);

  
  if (currentMillis - lastSensorRead >= 1000) {
    lastSensorRead = currentMillis;
    float t = dht.readTemperature();
    if (!isnan(t)) currentTemp = t;
  }
  
  currentGas = simGasMode ? 600 : analogRead(MQ2_PIN);

  bool cameraAlertActive = (currentMillis - alertTimer < 2000) && (alertTimer > 0) && !muteMode;
  String fanState = "OFF";
  String winState = "CLOSED";
  String sysState = "NORMAL";
  String lcdStatus = "SAFE";

  
  if (currentGas > GAS_THRESHOLD) {
    setLeds(HIGH, LOW, LOW);
    if (!muteMode) digitalWrite(BUZZER_PIN, HIGH);
    digitalWrite(FAN_IN3, HIGH);
    moveServoSafe(80);
    fanState = "ON"; 
    winState = "OPEN"; 
    sysState = "GAS_ALERT";
    lcdStatus = "GAS_ALERT";
  } 
  else if (cameraAlertActive) {
    setLeds(HIGH, LOW, LOW);
    digitalWrite(BUZZER_PIN, HIGH);
    sysState = "NORMAL";
    lcdStatus = "CAM_ALERT";
  }
  else if (currentTemp > TEMP_THRESHOLD) {
    setLeds(LOW, HIGH, LOW);
    digitalWrite(BUZZER_PIN, LOW);
    digitalWrite(FAN_IN3, HIGH);
    moveServoSafe(manualWindow ? 80 : 45);
    fanState = "ON"; 
    winState = "OPEN"; 
    sysState = "NORMAL";
    lcdStatus = "HIGH_TEMP";
  } 
  else {
    setLeds(LOW, LOW, HIGH);
    digitalWrite(BUZZER_PIN, LOW);

    if (manualFan) {
      digitalWrite(FAN_IN3, HIGH);
      fanState = "ON";
    } else {
      digitalWrite(FAN_IN3, LOW);
    }

    if (manualWindow) {
      moveServoSafe(80);
      winState = "OPEN";
    } else {
      moveServoSafe(5);
    }
  }

 
  if (currentMillis - lastSerialSend >= 350) {
    lastSerialSend = currentMillis;

    lcd.setCursor(0, 0);
    lcd.print("T:"); lcd.print(currentTemp, 1);
    lcd.print("C G:"); lcd.print(currentGas); lcd.print("   ");

    lcd.setCursor(0, 1);
    if (lcdStatus == "GAS_ALERT") lcd.print("ALERT: HIGH GAS!");
    else if (lcdStatus == "CAM_ALERT") lcd.print("DRIVER ALERT!   ");
    else if (lcdStatus == "HIGH_TEMP") lcd.print("HIGH TEMP! FAN  ");
    else if (muteMode) lcd.print("Mode: DEMO/MUTE ");
    else lcd.print("Status: SAFE    ");

    Serial.print("DATA,");
    Serial.print(currentTemp, 1); Serial.print(",");
    Serial.print(currentGas); Serial.print(",");
    Serial.print("95,");
    Serial.print(fanState); Serial.print(",");
    Serial.print(winState); Serial.print(",");
    Serial.println(sysState);
  }
}

void moveServoSafe(int angle) {
  if (angle != lastServoAngle) {
    windowServo.attach(SERVO_PIN);
    windowServo.write(angle);
    delay(450);
    windowServo.detach();
    lastServoAngle = angle;
  }
}

void setLeds(int red, int yellow, int green) {
  digitalWrite(RED_LED, red);
  digitalWrite(YELLOW_LED, yellow);
  digitalWrite(GREEN_LED, green);
}
