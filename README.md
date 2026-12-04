# 🚘 DriveGuard: Autonomous Driver Biometrics & Cabin Safety System

An integrated **Embedded Systems & Computer Vision** desktop telemetry project designed to enhance driver and cabin safety in real time using **Arduino Uno** and a **Python Dashboard**—operating 100% offline.

---

## 🎓 Academic Info & Team Members

* **Course:** `UR112` - Introduction to Computers (First Year - Term 1)
* **Supervised by:** Dr. Ahmed S. Salama

| Student Name | Student ID | Role |
| :--- | :---: | :--- |
| **Mai Elsayed Abdelmonem Elsayead** | `26030225` | Team Leader & Hardware Wiring |
| **Haya Tarek Diab Salama Elsabbah** | `26030065` | System Validation & Sensor Testing |
| **Menna Ibrahim Hussin Abdelhamed Alaam** | `26030203` | Python Dashboard & Visualization |
| **Mariam Medhat Abdullah Hassan Boray** | `26030358` | Mechanical Prototype & Documentation |

---

## ✨ Key Features

1. **Driver Access Security:**
   - The vehicle remains locked (Red LED active, engine stopped) until the driver logs into the Python Dashboard with valid credentials (`admin` / `1234`), unlocking the engine (Green LED active).
2. **Real-Time Driver Monitoring (Computer Vision):**
   - **Drowsiness & Distraction Detection:** Uses `OpenCV Haar Cascades` to track eye closure (> 1.2s) and head distraction (> 2.0s).
   - **Mobile Phone Detection:** Uses `YOLOv8n` (every 5 frames for optimal FPS) to detect mobile phone usage while driving.
   - **Audible & Hardware Alerts:** Triggers voice/audio warnings on the laptop and sends an `ALERT` signal to Arduino to activate the buzzer and red warning LED.
3. **Multi-Stage Automated Cabin Safety:**
   - **Thermal Management (`DHT11` + `5V Cooling Fan`):** Triggers a yellow warning LED on moderate heat and automatically activates the cooling fan via the `L298N` driver when temperature exceeds the threshold.
   - **Gas Leak Ventilation (`MQ-2` + `SG90 Servo`):** Automatically opens the cabin window (90°) and sounds the alarm upon detecting hazardous gas levels.
4. **Modern Telemetry Dashboard & Emergency Blackbox:**
   - Built with `CustomTkinter` (Dark Mode) featuring real-time `Matplotlib` dual-axis charts, CSV event logging, and an **Emergency Blackbox** that saves timestamped evidence snapshots locally.

---

## 🛠️ Hardware Components & Pinout

| Component | Arduino Pin | Notes |
| :--- | :---: | :--- |
| **LCD 16x2 (I2C - `0x27`)** | `A4` (SDA), `A5` (SCL) | Displays live Temp, Gas & Status |
| **DHT11 Temp Sensor** | `D2` | Cabin temperature monitoring |
| **MQ-2 Gas Sensor** | `A0` | Analog gas/smoke level reading |
| **Active Buzzer** | `D5` | Audible hazard alarm |
| **Status LEDs (R / Y / G)** | `D6` / `D9` / `D10` | Each connected with a `220Ω` resistor |
| **SG90 Micro Servo** | `D8` | Automated cabin window (`0°` / `90°`) |
| **L298N Motor Driver** | `D3` (IN1), `D4` (IN2), `D7` (IN3) | Drives wheel motor (`OUT1/2`) & cooling fan (`OUT3/4`) |

---

## 🚀 Installation & Usage

### 1. Arduino Setup
1. Open `DriveGuard_Arduino.ino` in **Arduino IDE**.
2. Install required libraries: `LiquidCrystal I2C` and `DHT sensor library`.
3. Upload the code to **Arduino Uno** and close the Serial Monitor.

### 2. Python Dashboard Setup
Install the required dependencies:
```bash
pip install customtkinter opencv-python ultralytics pyttsx3 pyserial matplotlib pillow
```
Run the dashboard:
```bash
python driveguard_dashboard.py
```
- **Default Login:** Username: `admin` | Password: `1234`
- Select your Arduino `COM` port (or `DEMO MODE`) and click **Connect & Start**.
-
