# 🚘 DriveGuard: Physiological Fatigue & Toxic Cabin Air Monitoring System

![Status](https://shields.io)
![Target](https://shields.io)
![Python](https://shields.io)
![Arduino](https://shields.io)
![License](https://shields.io)

**DriveGuard** is a real-time, low-cost physiological and environmental safety prototype designed to protect vehicle occupants against sudden driver fatigue, distraction, and hazardous cabin air conditions (toxic gas leaks and thermal stress).

* **Institution:** Faculty of Computers and Information Technology (FCIT), Innovation University, Egypt
* **Course:** UR112 – Introduction to Computers (First Year – Term 1)
* **Academic Supervisor:** Dr. Eng. Ahmed S. Salama

---

## 👥 Project Team

| Student Name | Role & Responsibilities |
| :--- | :--- |
| **Mai Elsayed Abdelmonem Elsayead** | Team Leader & Lead Developer (Computer Vision, Python GUI & Flask Server) |
| **Haya Tarek Diab Salama Elsabbah** | Hardware Wiring, Breadboard Prototyping & Sensor Calibration |
| **Menna Ibrahim Hussin Abdelhamed Alaam** | Arduino Firmware Logic (`millis()`), Actuator Control & Simulation |
| **Mariam Medhat Abdullah Hassan Boray** | Technical Research, Experimental Data Logging & Documentation |

---

## ✨ System Capabilities Overview

| Module | Technology Used | Core Function |
| :--- | :--- | :--- |
| **Biometric & Remote Access** | OpenCV Haar Cascade + Flask Web App | Unlocks vehicle via **Face ID**, password (`admin/1234`), or local Wi-Fi mobile remote (`http://<ip>:5000`). |
| **Ocular Fatigue Detection** | OpenCV Eye Classifier | Detects continuous eye closure (`> 1.2 s`) as microsleep/fatigue and triggers immediate intervention. |
| **Distraction & Phone Tracking** | YOLOv8n (`MS COCO Class 67`) | Detects mobile phone usage and head distraction (`> 2.0 s`), updating a live **Driver Safety Score (%)**. |
| **Toxic Gas Protection** | MQ-2 Analog Gas Sensor | Triggers buzzer, exhaust fan, and opens servo window (`80°`) when gas concentration exceeds `250 ppm`. |
| **Thermal Stress Mitigation** | DHT11 Digital Sensor | Activates cooling fan and opens ventilation window (`45°`) when cabin temperature exceeds `25.0 °C`. |
| **Blackbox & Telemetry** | Matplotlib + CSV Logger | Plots live temperature/gas curves, saves timestamped emergency snapshots, and exports CSV logs. |

---

## 🔌 Hardware Pinout & Wiring Table

| Component | Arduino Uno Pin | Signal Type | Function |
| :--- | :---: | :---: | :--- |
| **MQ-2 Gas Sensor** | `A0` | Analog Input | Measures cabin gas/smoke levels (`0–1023` ADC) |
| **DHT11 Sensor** | `D2` | Digital Input | Measures cabin temperature (`°C`) |
| **Traction Motor (`L298N`)** | `D3`, `D4` | Digital Output | Simulates vehicle engine motion / emergency halt |
| **Active Buzzer** | `D5` | Digital Output | Audible emergency alarm |
| **Status LEDs (R / Y / G)** | `D6`, `D9`, `D10` | Digital Output | Visual indicators (Danger / Heat Warning / Safe) |
| **Cooling Fan (`L298N IN3`)** | `D7` | Digital Output | Exhaust ventilation fan control |
| **SG90 Window Servo** | `D8` | PWM Output | Actuates cabin window (`5°` closed, `45°` partial, `80°` open) |
| **16x2 I2C LCD Display** | `A4 (SDA)`, `A5 (SCL)` | I2C Bus | Displays real-time temperature, gas, and system status |

---

## 📊 Experimental Results & Latency Benchmarks

| Test Scenario | Trigger Condition | Measured Latency | Automated System Response |
| :--- | :--- | :---: | :--- |
| **Toxic Gas Leak** | `Gas > 250 ppm` | `< 350 ms` | Red LED, Buzzer ON, Fan ON, Window `80°`, Snapshot Saved |
| **Cabin Overheating** | `Temp > 25.0 °C` | `< 1000 ms` | Yellow LED, Fan ON, Window `45°` |
| **Driver Microsleep** | `Eyes closed > 1.2 s` | `~1.25 s` | Motor Halt, Voice Warning, Buzzer, Safety Score Drop |
| **Mobile Phone Usage** | `YOLOv8 conf ≥ 0.45` | `~160 ms` | Motor Halt, Voice Warning, Blackbox Snapshot |

---

## 💰 Bill of Materials (Cost Breakdown)

| Component | Quantity | Unit Cost (USD) | Total Cost (USD) |
| :--- | :---: | :---: | :---: |
| Arduino Uno R3 Microcontroller | 1 | \$7.00 | \$7.00 |
| MQ-2 Gas & Air Quality Sensor Module | 1 | \$2.00 | \$2.00 |
| DHT11 Temperature & Humidity Sensor | 1 | \$1.50 | \$1.50 |
| L298N Dual H-Bridge Motor Driver | 1 | \$2.50 | \$2.50 |
| SG90 Micro Servo Motor | 1 | \$2.00 | \$2.00 |
| DC Gear Motor + 5V Cooling Fan | 2 | \$2.00 | \$4.00 |
| 16x2 I2C LCD + Buzzer + LEDs | 1 set | \$3.50 | \$3.50 |
| Breadboard, Jumper Wires & Base | 1 set | \$3.50 | \$3.50 |
| **Total Hardware Prototype Cost** | | | **\$26.00 USD** |

---

## 📁 Repository Structure & Quick Start

```text
DriveGuard/
├── Firmware/
│   └── DriveGuard_Arduino.ino   # Non-blocking millis() embedded control
├── Software/
│   └── test.py                  # Multi-threaded Python GUI, Vision & Flask server
├── assets/
│   ├── architecture.png         # System architecture diagram
│   ├── dashboard.png            # Desktop dashboard screenshot
│   └── hardware.jpg             # Hardware prototype photo
└── README.md
```

### Run Instructions
1. **Upload Firmware:** Open `Firmware/DriveGuard_Arduino.ino` in Arduino IDE, select **Arduino Uno**, and click **Upload**.
2. **Install Python Libraries:**
   ```bash
   pip install customtkinter opencv-python pillow ultralytics pyttsx3 pyserial flask matplotlib
   ```
3. **Launch System:** Run `python Software/test.py`, unlock via **Face ID** or `http://<local-ip>:5000`, and select your Arduino `COM` port.

---

## 📜 License
Licensed under the **MIT License** for academic and research purposes.
