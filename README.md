🚘 DriveGuard: Physiological Fatigue & Toxic Cabin Air Monitoring System





DriveGuard is a real-time, low-cost physiological and environmental monitoring prototype designed to protect vehicle occupants against acute driver fatigue, cognitive distraction, and hazardous in-cabin air conditions (toxic gas leaks and thermal stress).
• Institution: Faculty of Computers and Information Technology (FCIT), Innovation University, Egypt
• Course: UR112 – Introduction to Computers (First Year – Term 1)
• Academic Supervisor: Dr. Eng. Ahmed S. Salama

👥 Project Team


Student Name	Role
Mai Elsayed Abdelmonem Elsayead
	Team Leader & Lead Developer (Vision, Python GUI & Flask Server)
Haya Tarek Diab Salama Elsabbah
	Hardware Wiring, Breadboard Assembly & Sensor Calibration
Menna Ibrahim Hussin Abdelhamed Alaam
	Arduino Firmware Logic (millis()), Actuator Control & Simulation
Mariam Medhat Abdullah Hassan Boray
	Technical Research, Experimental Logging & Documentation

👥 Project TeamExport to Sheets

✨ Key System Features

1. Multi-Mode Vehicle Access & Local Mobile Remote:
	• Biometric Face ID Unlock: Scans the driver's face via webcam (OpenCV) before enabling engine ignition.
	• Password Fallback: Secure credential login (admin / 1234).
	• Embedded Flask Mobile Web App: Hosts a responsive web dashboard over local Wi-Fi/Hotspot (http://<local-ip>:5000) for remote unlocking, live telemetry monitoring, and manual actuator testing.
2. Real-Time Physiological & Behavioral Monitoring:
	• Ocular Fatigue (Microsleep) Detection: Tracks continuous eye closure (> 1.2 s) using OpenCV Haar Cascades.
	• Visual & Cognitive Distraction: Detects head pose deviation (> 2.0 s) and mobile phone usage (YOLOv8n, MS COCO Class 67).
	• Dynamic Driver Safety Score (%): Continuously evaluates driver alertness in real time, triggering offline voice alerts (pyttsx3), halting the traction motor, and logging timestamped blackbox snapshots.
3. Autonomous Cabin Air & Thermal Protection:
	• Toxic Gas & Smoke Intervention (MQ-2): Automatically triggers audio-visual alarms, activates the 5V exhaust fan, and opens the servo-controlled window (5°–80° safe angle range) when gas exceeds 250 ppm.
	• Thermal Stress Mitigation (DHT11): Activates cabin ventilation automatically when temperature exceeds 25.0 °C.

🏗️ System Architecture & Repository Structure

The system operates across three synchronized layers communicating via USB Serial UART (9600 baud) and local HTTP/JSON:
Show Code
(Tip: Upload your 3 images inside an assets/ folder in your repository to display them below)


📊 Experimental Results & Performance Metrics


Test Scenario	Sensor / Model	Trigger Threshold	Measured Response Latency	Automated Action
Toxic Gas Leak
	MQ-2 Analog Sensor	> 250 ppm	< 350 ms	Buzzer ON, Fan ON, Window 80°
Cabin Overheating
	DHT11 Digital Sensor	> 25.0 °C	< 1000 ms	Yellow LED ON, Fan ON, Window 45°
Driver Microsleep
	OpenCV Haar Cascade	Eye closure > 1.2 s	~1.25 s	Motor Stop, Voice Alert, Blackbox Snap
Phone Distraction
	YOLOv8n (Class 67)	Confidence ≥ 0.45	~160 ms (every 5th frame)	Motor Stop, Voice Alert, Score Drop

📊 Experimental Results & Performance MetricsExport to Sheets

💰 Bill of Materials (Cost Breakdown)


Component	Quantity	Unit Cost (USD)	Total Cost (USD)
Arduino Uno R3 Microcontroller
	1	$7.00	$7.00
MQ-2 Gas & Air Quality Sensor Module
	1	$2.00	$2.00
DHT11 Temperature & Humidity Sensor
	1	$1.50	$1.50
L298N Dual H-Bridge Motor Driver
	1	$2.50	$2.50
SG90 Micro Servo Motor (Window Actuator)
	1	$2.00	$2.00
DC Gear Motor + 5V Cooling Fan
	2	$2.00	$4.00
16x2 I2C LCD Display + Buzzer + LEDs
	1 set	$3.50	$3.50
Breadboard, Jumper Wires & Mounting Base
	1 set	$3.50	$3.50
Total Prototype Hardware Cost
			$26.00 USD

💰 Bill of Materials (Cost Breakdown)Export to Sheets

🚀 Installation & Quick Start


1. Hardware Setup (Firmware/)

1. Open Firmware/DriveGuard_Arduino.ino in Arduino IDE.
2. Install required libraries: LiquidCrystal_I2C, DHT sensor library, and Servo.
3. Select Arduino Uno and your active COM port, then click Upload.

2. Software Setup (Software/)

1. Install Python dependencies:bash
pip install customtkinter opencv-python pillow ultralytics pyttsx3 pyserial flask matplotlib
Use code with caution.
2. Run the main application:bash
python Software/test.py
Use code with caution.
3. Unlock via Face ID, password , or open the displayed local URL on your smartphone browser.

📜 License

This project is licensed under the MIT License – feel free to use and adapt it for educational and research purposes.
