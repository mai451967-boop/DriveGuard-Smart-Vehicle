import os
import sys
import csv
import time
import socket
import threading
import subprocess
from collections import deque
from datetime import datetime

import cv2
import numpy as np
import serial
import serial.tools.list_ports
import winsound
import customtkinter as ctk
from tkinter import filedialog, messagebox
from PIL import Image, ImageTk
from flask import Flask, jsonify, render_template_string
from ultralytics import YOLO

import matplotlib
matplotlib.use("TkAgg")
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

# ==============================================================================
# CONFIGURATION & THEME
# ==============================================================================
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

COLOR_BG = "#0F172A"
COLOR_CARD = "#1E293B"
COLOR_ACCENT = "#38BDF8"
COLOR_SUCCESS = "#10B981"
COLOR_WARNING = "#F59E0B"
COLOR_DANGER = "#EF4444"
COLOR_TEXT = "#F8FAFC"
COLOR_MUTED = "#94A3B8"

EVIDENCE_DIR = os.path.join(os.getcwd(), "Emergency_Evidence")
os.makedirs(EVIDENCE_DIR, exist_ok=True)


def get_local_ip() -> str:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


# ==============================================================================
# MOBILE WEB INTERFACE TEMPLATE (FLASK) - CONTROLS, TELEMETRY & INSTANT ALERTS
# ==============================================================================
MOBILE_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>DriveGuard AI - Companion</title>
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }
        body { background-color: #0F172A; color: #F8FAFC; padding: 16px; }
        .header { text-align: center; margin-bottom: 16px; padding-bottom: 12px; border-bottom: 1px solid #334155; }
        .header h1 { font-size: 1.4rem; color: #38BDF8; letter-spacing: 0.5px; }
        .header p { font-size: 0.85rem; color: #94A3B8; margin-top: 4px; }
        .badge { display: inline-block; padding: 4px 10px; border-radius: 999px; font-size: 0.75rem; font-weight: 700; margin-top: 8px; }
        .locked { background: #7F1D1D; color: #FCA5A5; }
        .unlocked { background: #064E3B; color: #6EE7B7; }

        .alert-banner { display: none; background: #DC2626; color: white; padding: 13px; border-radius: 10px; text-align: center; font-weight: 700; margin-bottom: 14px; animation: pulse 1s infinite; }
        @keyframes pulse { 0% { opacity: 1; } 50% { opacity: 0.72; } 100% { opacity: 1; } }

        .grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin-bottom: 18px; }
        .card { background: #1E293B; padding: 14px; border-radius: 12px; border: 1px solid #334155; }
        .card.full { grid-column: span 2; }
        .label { font-size: 0.75rem; color: #94A3B8; text-transform: uppercase; letter-spacing: 0.5px; }
        .value { font-size: 1.45rem; font-weight: 700; margin-top: 6px; color: #F8FAFC; }

        .controls { display: flex; flex-direction: column; gap: 10px; }
        button { width: 100%; padding: 14px; border: none; border-radius: 10px; font-size: 1rem; font-weight: 600; cursor: pointer; color: white; transition: opacity 0.15s; }
        button:active { opacity: 0.82; }
        .btn-unlock { background: #10B981; }
        .btn-fan { background: #0284C7; }
        .btn-win { background: #6366F1; }
        .btn-gas { background: #DC2626; }
    </style>
</head>
<body>
    <div class="header">
        <h1>🛡️ DriveGuard AI</h1>
        <p>Driver: <span id="driver">Mai</span></p>
        <div id="lockBadge" class="badge locked">SYSTEM LOCKED</div>
    </div>

    <div id="alertBanner" class="alert-banner">⚠️ DANGER ALERT DETECTED!</div>

    <div class="grid">
        <div class="card">
            <div class="label">Temperature</div>
            <div class="value" id="temp">-- °C</div>
        </div>
        <div class="card">
            <div class="label">Gas Level</div>
            <div class="value" id="gas">-- ppm</div>
        </div>
        <div class="card">
            <div class="label">Safety Score</div>
            <div class="value" id="score">100%</div>
        </div>
        <div class="card">
            <div class="label">Cabin State</div>
            <div class="value" id="cabin" style="font-size:1.1rem;">SAFE</div>
        </div>
        <div class="card full">
            <div class="label">Actuators & Connection</div>
            <div class="value" id="actuators" style="font-size:0.95rem; font-weight:500; color:#CBD5E1;">Fan: OFF | Window: CLOSED | DEMO MODE</div>
        </div>
    </div>

    <div class="controls">
        <button class="btn-unlock" onclick="sendCmd('/cmd/unlock')">🔓 Unlock PC & Auto-Connect Hardware</button>
        <button class="btn-fan" onclick="sendCmd('/cmd/fan')">🌀 Toggle Exhaust Fan</button>
        <button class="btn-win" onclick="sendCmd('/cmd/window')">🪟 Toggle Cabin Window</button>
        <button class="btn-gas" onclick="sendCmd('/cmd/gas')">⚠️ Toggle Gas Leak Simulation</button>
    </div>

    <script>
        let lastAlertText = "";

        async function fetchStatus() {
            try {
                const res = await fetch('/status');
                const data = await res.json();
                document.getElementById('driver').innerText = data.driver_name;
                document.getElementById('temp').innerText = data.temp.toFixed(1) + ' °C';
                document.getElementById('gas').innerText = data.gas + ' ppm';
                document.getElementById('score').innerText = Math.round(data.safety_score) + '%';
                document.getElementById('cabin').innerText = data.cabin_state;
                document.getElementById('actuators').innerText =
                    `Fan: ${data.fan_state} | Window: ${data.window_state} | ${data.connection_mode}`;

                const badge = document.getElementById('lockBadge');
                if (data.unlocked) {
                    badge.innerText = 'DASHBOARD UNLOCKED';
                    badge.className = 'badge unlocked';
                } else {
                    badge.innerText = 'SYSTEM LOCKED';
                    badge.className = 'badge locked';
                }

                const cabinEl = document.getElementById('cabin');
                cabinEl.style.color = data.cabin_state === 'SAFE' ? '#10B981' : '#EF4444';

                const banner = document.getElementById('alertBanner');
                if (data.active_alert) {
                    banner.style.display = 'block';
                    banner.innerText = '⚠️ ' + data.active_alert;
                    if (lastAlertText !== data.active_alert) {
                        lastAlertText = data.active_alert;
                        if (navigator.vibrate) navigator.vibrate([300, 150, 300]);
                    }
                } else {
                    banner.style.display = 'none';
                    lastAlertText = "";
                }
            } catch (e) {
                console.error(e);
            }
        }

        async function sendCmd(endpoint) {
            try {
                await fetch(endpoint, { method: 'POST' });
                fetchStatus();
            } catch (e) {
                console.error(e);
            }
        }

        setInterval(fetchStatus, 1000);
        fetchStatus();
    </script>
</body>
</html>
"""

# ==============================================================================
# MAIN APPLICATION CLASS
# ==============================================================================
class DriveGuardApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("DriveGuard - Physiological Fatigue & Toxic Cabin Air Monitor")
        self.geometry("1280x780")
        self.minsize(1180, 720)
        self.configure(fg_color=COLOR_BG)

        # Shared State
        self.state_lock = threading.Lock()
        self.running = True
        self.unlocked = False
        self.driver_name = "Mai"

        # Hardware / Telemetry State
        self.serial_conn = None
        self.demo_mode = True
        self.selected_port = "DEMO MODE"
        self.temp = 24.5
        self.gas = 140
        self.humidity = 45.0
        self.fan_state = "OFF"
        self.window_state = "CLOSED"
        self.window_anim_pos = 0.0
        self.system_state = "NORMAL"
        self.cabin_state = "SAFE"
        self.sim_gas_active = False

        # Vision & Safety State
        self.safety_score = 100.0
        self.cam_alert_active = True
        self.latest_frame = None
        self.drowsy_start = None
        self.distracted_start = None
        self.last_alert_time = 0.0
        self.last_snapshot_time = 0.0

        # Chart Data (Last 30 readings)
        self.temp_history = deque([24.5] * 30, maxlen=30)
        self.gas_history = deque([140] * 30, maxlen=30)

        # Event Log Buffer
        self.event_logs = []

        # Voice Engine Queue & Thread
        self.tts_queue = []
        self.tts_lock = threading.Lock()
        self._start_tts_worker()

        # Load CV Models (Haar Cascades & YOLOv8n)
        self.face_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        )
        self.eye_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + "haarcascade_eye.xml"
        )
        self.yolo_model = None
        threading.Thread(target=self._load_yolo_model, daemon=True).start()

        # Start Background Threads
        self.local_ip = get_local_ip()
        self._start_flask_server()
        threading.Thread(target=self._telemetry_worker, daemon=True).start()
        # UI Containers
        self.login_frame = None
        self.dashboard_frame = None

        self.build_login_screen()
        self.protocol("WM_DELETE_WINDOW", self.on_closing)

    # --------------------------------------------------------------------------
    # BACKGROUND WORKERS (TTS, YOLO, TELEMETRY, FLASK)
    # --------------------------------------------------------------------------
    def _load_yolo_model(self):
        try:
            self.yolo_model = YOLO("yolov8n.pt")
            self.log_event("AI Engine: YOLOv8n vision model loaded.")
        except Exception as e:
            self.log_event(f"AI Warning: YOLOv8n load issue ({e}).")

    def _start_tts_worker(self):
        pass

    def trigger_voice_alert(self, message: str = ""):
        now = time.time()
        if now - self.last_alert_time >= 2.5:
            self.last_alert_time = now

            def play_buzzer():
                try:
                    for _ in range(2):
                        winsound.Beep(1400, 220)
                        time.sleep(0.06)
                except Exception:
                    print("\a")

            threading.Thread(target=play_buzzer, daemon=True).start()

    def _start_flask_server(self):
        flask_app = Flask(__name__)

        @flask_app.route("/")
        def index():
            return render_template_string(MOBILE_HTML)

        @flask_app.route("/status")
        def status():
            with self.state_lock:
                alert_msg = ""
                if self.cabin_state != "SAFE":
                    alert_msg = f"CABIN HAZARD: {self.cabin_state} ({self.gas} ppm)"
                elif time.time() - self.last_snapshot_time < 4.0 and self.event_logs:
                    alert_msg = self.event_logs[-1][1]

                return jsonify({
                    "unlocked": self.unlocked,
                    "driver_name": self.driver_name,
                    "temp": self.temp,
                    "gas": self.gas,
                    "humidity": self.humidity,
                    "fan_state": self.fan_state,
                    "window_state": self.window_state,
                    "cabin_state": self.cabin_state,
                    "safety_score": self.safety_score,
                    "active_alert": alert_msg,
                    "connection_mode": "DEMO MODE" if self.demo_mode else f"ARDUINO ({self.selected_port})",
                })

        @flask_app.route("/cmd/unlock", methods=["POST"])
        def cmd_unlock():
            self.after(0, self.remote_unlock_and_connect)
            return jsonify({"status": "ok"})

        @flask_app.route("/cmd/fan", methods=["POST"])
        def cmd_fan():
            self.after(0, self.toggle_fan)
            return jsonify({"status": "ok"})

        @flask_app.route("/cmd/window", methods=["POST"])
        def cmd_window():
            self.after(0, self.toggle_window)
            return jsonify({"status": "ok"})

        @flask_app.route("/cmd/gas", methods=["POST"])
        def cmd_gas():
            self.after(0, self.toggle_sim_gas)
            return jsonify({"status": "ok"})

        def run_flask():
            import logging
            log = logging.getLogger("werkzeug")
            log.setLevel(logging.ERROR)
            flask_app.run(host="0.0.0.0", port=5000, debug=False, use_reloader=False)

        threading.Thread(target=run_flask, daemon=True).start()

    def _telemetry_worker(self):
        demo_tick = 0
        while self.running:
            if not self.demo_mode and self.serial_conn and self.serial_conn.is_open:
                try:
                    if self.serial_conn.in_waiting > 0:
                        raw_line = self.serial_conn.readline().decode("utf-8", errors="ignore").strip()
                        if raw_line.startswith("DATA,"):
                            parts = raw_line.split(",")
                            if len(parts) >= 7:
                                t_val = float(parts[1])
                                g_val = int(float(parts[2]))
                                h_val = float(parts[3])
                                f_st = parts[4].strip().upper()
                                w_st = parts[5].strip().upper()
                                s_st = parts[6].strip().upper()

                                with self.state_lock:
                                    self.temp = t_val
                                    self.gas = g_val
                                    self.humidity = h_val
                                    self.fan_state = f_st
                                    self.window_state = w_st
                                    self.system_state = s_st
                                    self.cabin_state = "GAS DANGER" if (g_val > 300 or s_st != "NORMAL") else "SAFE"
                                    self.temp_history.append(self.temp)
                                    self.gas_history.append(self.gas)

                                if self.unlocked:
                                    self.after(0, self.refresh_telemetry_ui)
                                if g_val > 300:
                                    self.after(0, lambda: self.handle_hazard("HIGH CABIN GAS", capture_cam=True))
                except Exception as e:
                    self.after(0, lambda err=e: self.log_event(f"Serial Read Error: {err}"))
                    self.demo_mode = True
                time.sleep(0.05)
            else:
                demo_tick += 1
                if demo_tick % 10 == 0:
                    with self.state_lock:
                        fluct_t = np.sin(demo_tick * 0.05) * 0.6
                        self.temp = round(24.5 + fluct_t, 1)
                        if self.sim_gas_active:
                            self.gas = min(850, self.gas + int(np.random.randint(35, 65)))
                        else:
                            self.gas = max(135, self.gas - 45) if self.gas > 165 else int(140 + np.random.randint(-8, 12))

                        if self.gas > 300:
                            self.cabin_state = "GAS HAZARD"
                            if self.fan_state == "OFF":
                                self.fan_state = "ON"
                            if self.window_state == "CLOSED":
                                self.window_state = "OPEN"
                        else:
                            self.cabin_state = "SAFE"

                        self.temp_history.append(self.temp)
                        self.gas_history.append(self.gas)

                    if self.unlocked:
                        self.after(0, self.refresh_telemetry_ui)
                    if self.gas > 300:
                        self.after(0, lambda: self.handle_hazard("HIGH CABIN GAS", capture_cam=True))
                time.sleep(0.1)
                # --------------------------------------------------------------------------
    # SERIAL HARDWARE HELPERS
    # --------------------------------------------------------------------------
    def get_available_ports(self):
        ports = [p.device for p in serial.tools.list_ports.comports()]
        return ["DEMO MODE"] + ports

    def send_serial_command(self, cmd: str):
        if not self.demo_mode and self.serial_conn and self.serial_conn.is_open:
            try:
                payload = cmd if cmd.endswith("\n") else f"{cmd}\n"
                self.serial_conn.write(payload.encode("utf-8"))
            except Exception as e:
                self.log_event(f"Serial Write Error ({cmd}): {e}")

    def connect_serial(self, port_choice: str):
        if self.serial_conn and self.serial_conn.is_open:
            try:
                self.serial_conn.close()
            except Exception:
                pass
            self.serial_conn = None

        if port_choice == "DEMO MODE":
            self.demo_mode = True
            self.selected_port = "DEMO MODE"
            self.log_event("System switched to DEMO MODE (Simulated Telemetry).")
            return

        try:
            self.serial_conn = serial.Serial(port_choice, 9600, timeout=1)
            time.sleep(2.5)
            self.demo_mode = False
            self.selected_port = port_choice
            self.send_serial_command("START\n")
            time.sleep(0.2)
            self.send_serial_command("START\n")
            self.log_event(f"Connected to Arduino Uno on {port_choice} at 9600 baud.")
        except Exception as e:
            self.demo_mode = True
            self.selected_port = "DEMO MODE"
            self.log_event(f"Failed to connect {port_choice}: {e}. Falling back to DEMO MODE.")
            if hasattr(self, "port_dropdown") and self.port_dropdown.winfo_exists():
                self.port_dropdown.set("DEMO MODE")

    # --------------------------------------------------------------------------
    # SCREEN 1: MULTI-MODE LOGIN SCREEN
    # --------------------------------------------------------------------------
    def build_login_screen(self):
        if self.dashboard_frame:
            self.dashboard_frame.destroy()

        self.login_frame = ctk.CTkFrame(self, fg_color=COLOR_BG)
        self.login_frame.pack(fill="both", expand=True)

        card = ctk.CTkFrame(
            self.login_frame,
            width=460,
            fg_color=COLOR_CARD,
            corner_radius=16,
            border_width=1,
            border_color="#334155",
        )
        card.place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(
            card,
            text="🛡️ DriveGuard AI",
            font=ctk.CTkFont(size=28, weight="bold"),
            text_color=COLOR_ACCENT,
        ).pack(pady=(28, 4), padx=36)

        ctk.CTkLabel(
            card,
            text="Autonomous Driver & Cabin Safety Authentication",
            font=ctk.CTkFont(size=13),
            text_color=COLOR_MUTED,
        ).pack(pady=(0, 20), padx=36)

        ctk.CTkLabel(card, text="Driver Name", font=ctk.CTkFont(size=12, weight="bold"), anchor="w").pack(
            fill="x", padx=36
        )
        self.entry_driver = ctk.CTkEntry(card, height=38, corner_radius=8)
        self.entry_driver.insert(0, self.driver_name)
        self.entry_driver.pack(fill="x", padx=36, pady=(4, 14))

        ctk.CTkLabel(
            card, text="Hardware Interface (Arduino Uno)", font=ctk.CTkFont(size=12, weight="bold"), anchor="w"
        ).pack(fill="x", padx=36)
        self.login_port_var = ctk.StringVar(value="DEMO MODE")
        self.login_port_menu = ctk.CTkOptionMenu(
            card,
            values=self.get_available_ports(),
            variable=self.login_port_var,
            height=36,
            corner_radius=8,
        )
        self.login_port_menu.pack(fill="x", padx=36, pady=(4, 18))

        self.btn_face_id = ctk.CTkButton(
            card,
            text="📷 Face ID Biometric Unlock (4s Scan)",
            height=44,
            corner_radius=10,
            fg_color=COLOR_SUCCESS,
            hover_color="#059669",
            font=ctk.CTkFont(size=14, weight="bold"),
            command=self.start_face_id_unlock,
        )
        self.btn_face_id.pack(fill="x", padx=36, pady=(0, 14))

        self.login_status_label = ctk.CTkLabel(
            card,
            text="Ready for biometric, password, or mobile unlock.",
            font=ctk.CTkFont(size=12),
            text_color=COLOR_MUTED,
        )
        self.login_status_label.pack(pady=(0, 14))

        ctk.CTkFrame(card, height=1, fg_color="#334155").pack(fill="x", padx=36, pady=6)

        ctk.CTkLabel(
            card, text="Manual Override Credentials", font=ctk.CTkFont(size=12, weight="bold"), anchor="w"
        ).pack(fill="x", padx=36, pady=(8, 4))
        cred_row = ctk.CTkFrame(card, fg_color="transparent")
        cred_row.pack(fill="x", padx=36, pady=(0, 10))

        self.entry_user = ctk.CTkEntry(cred_row, placeholder_text="Username (admin)", height=36)
        self.entry_user.pack(side="left", fill="x", expand=True, padx=(0, 6))

        self.entry_pass = ctk.CTkEntry(cred_row, placeholder_text="Password (1234)", show="*", height=36)
        self.entry_pass.pack(side="right", fill="x", expand=True, padx=(6, 0))

        ctk.CTkButton(
            card,
            text="🔑 Login with Password",
            height=38,
            corner_radius=8,
            fg_color="#334155",
            hover_color="#475569",
            command=self.password_login,
        ).pack(fill="x", padx=36, pady=(0, 18))

        mobile_box = ctk.CTkFrame(card, fg_color="#0F172A", corner_radius=10, border_width=1, border_color="#334155")
        mobile_box.pack(fill="x", padx=36, pady=(0, 26))

        ctk.CTkLabel(
            mobile_box,
            text="📱 Remote Mobile Companion URL:",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=COLOR_MUTED,
        ).pack(pady=(8, 2))

        ctk.CTkLabel(
            mobile_box,
            text=f"http://{self.local_ip}:5000",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=COLOR_ACCENT,
        ).pack(pady=(0, 8))

    def start_face_id_unlock(self):
        self.btn_face_id.configure(state="disabled", text="Scanning Webcam (4s)...")
        self.login_status_label.configure(text="Looking for driver face...", text_color=COLOR_ACCENT)

        def scan_worker():
            cap = cv2.VideoCapture(0)
            detected = False
            start_t = time.time()

            while time.time() - start_t < 4.0:
                ret, frame = cap.read()
                if not ret:
                    time.sleep(0.1)
                    continue
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                faces = self.face_cascade.detectMultiScale(gray, scaleFactor=1.15, minNeighbors=5, minSize=(80, 80))
                if len(faces) > 0:
                    detected = True
                    break
                time.sleep(0.05)

            cap.release()
            self.after(0, lambda: self._finish_face_id(detected))

        threading.Thread(target=scan_worker, daemon=True).start()

    def _finish_face_id(self, detected: bool):
        if not self.login_frame or not self.login_frame.winfo_exists():
            return
        self.btn_face_id.configure(state="normal", text="📷 Face ID Biometric Unlock (4s Scan)")
        if detected:
            name = self.entry_driver.get().strip() or "Mai"
            port = self.login_port_var.get()
            self.complete_unlock(name, port, method="Face ID Biometric")
        else:
            self.login_status_label.configure(
                text="Face not recognized within 4s. Try again or use password.",
                text_color=COLOR_DANGER,
            )

    def password_login(self):
        user = self.entry_user.get().strip()
        pwd = self.entry_pass.get().strip()
        if user == "admin" and pwd == "1234":
            name = self.entry_driver.get().strip() or "Mai"
            port = self.login_port_var.get()
            self.complete_unlock(name, port, method="Admin Credentials")
        else:
            self.login_status_label.configure(
                text="Invalid credentials (Expected: admin / 1234).", text_color=COLOR_DANGER
            )

    def remote_unlock_and_connect(self):
        if self.unlocked:
            return
        name = "Mai"
        if self.entry_driver and self.entry_driver.winfo_exists():
            name = self.entry_driver.get().strip() or "Mai"

        ports = [p.device for p in serial.tools.list_ports.comports()]
        chosen_port = ports[0] if ports else "DEMO MODE"
        self.complete_unlock(name, chosen_port, method="Mobile Companion Remote Unlock")

    def complete_unlock(self, driver_name: str, port_choice: str, method: str):
        with self.state_lock:
            self.driver_name = driver_name
            self.unlocked = True

        self.connect_serial(port_choice)
        self.build_main_dashboard()
        self.log_event(f"System unlocked by {driver_name} via {method}.")
        self.trigger_voice_alert(f"Welcome {driver_name}. DriveGuard A I systems online.")
        # --------------------------------------------------------------------------
    # SCREEN 2: MAIN AUTONOMOUS SAFETY DASHBOARD
    # --------------------------------------------------------------------------
    def build_main_dashboard(self):
        if self.login_frame:
            self.login_frame.destroy()

        self.dashboard_frame = ctk.CTkFrame(self, fg_color=COLOR_BG)
        self.dashboard_frame.pack(fill="both", expand=True, padx=14, pady=12)

        topbar = ctk.CTkFrame(self.dashboard_frame, height=54, fg_color=COLOR_CARD, corner_radius=12)
        topbar.pack(fill="x", pady=(0, 12))

        ctk.CTkLabel(
            topbar,
            text=f"🛡️ DriveGuard AI  |  Driver: {self.driver_name}",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color=COLOR_ACCENT,
        ).pack(side="left", padx=18, pady=10)

        ctk.CTkLabel(
            topbar,
            text=f"📱 Mobile App: http://{self.local_ip}:5000",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=COLOR_MUTED,
        ).pack(side="left", padx=16)

        self.dash_port_var = ctk.StringVar(value=self.selected_port)
        self.port_dropdown = ctk.CTkOptionMenu(
            topbar,
            values=self.get_available_ports(),
            variable=self.dash_port_var,
            width=145,
            command=self.connect_serial,
        )
        self.port_dropdown.pack(side="right", padx=(6, 16), pady=10)

        ctk.CTkButton(
            topbar,
            text="🔒 Lock",
            width=80,
            fg_color="#334155",
            hover_color="#475569",
            command=self.lock_dashboard,
        ).pack(side="right", padx=6, pady=10)

        content = ctk.CTkFrame(self.dashboard_frame, fg_color="transparent")
        content.pack(fill="both", expand=True)

        # -------------------- LEFT PANEL (AI VISION) --------------------
        left_panel = ctk.CTkFrame(content, width=530, fg_color=COLOR_CARD, corner_radius=14)
        left_panel.pack(side="left", fill="y", padx=(0, 12))
        left_panel.pack_propagate(False)

        vision_header = ctk.CTkFrame(left_panel, fg_color="transparent")
        vision_header.pack(fill="x", padx=16, pady=(14, 8))

        ctk.CTkLabel(
            vision_header,
            text="👁️ Driver AI Vision Monitor",
            font=ctk.CTkFont(size=16, weight="bold"),
        ).pack(side="left")

        self.btn_cam_alert = ctk.CTkButton(
            vision_header,
            text="Cam Alert: ACTIVE",
            width=155,
            height=32,
            fg_color=COLOR_SUCCESS,
            hover_color="#059669",
            font=ctk.CTkFont(size=12, weight="bold"),
            command=self.toggle_cam_alert,
        )
        self.btn_cam_alert.pack(side="right")

        video_holder = ctk.CTkFrame(left_panel, width=500, height=360, fg_color="#020617", corner_radius=10)
        video_holder.pack(padx=15, pady=6)
        video_holder.pack_propagate(False)

        self.video_label = ctk.CTkLabel(video_holder, text="Initializing Camera Stream...", text_color=COLOR_MUTED)
        self.video_label.pack(fill="both", expand=True)

        self.vision_status_banner = ctk.CTkLabel(
            left_panel,
            text="STATUS: DRIVER FOCUSED & ALERT",
            height=38,
            corner_radius=8,
            fg_color="#064E3B",
            text_color="#6EE7B7",
            font=ctk.CTkFont(size=13, weight="bold"),
        )
        self.vision_status_banner.pack(fill="x", padx=15, pady=(8, 10))

        log_header = ctk.CTkFrame(left_panel, fg_color="transparent")
        log_header.pack(fill="x", padx=15, pady=(4, 4))

        ctk.CTkLabel(
            log_header,
            text="📼 Blackbox Event & Evidence Log",
            font=ctk.CTkFont(size=13, weight="bold"),
        ).pack(side="left")

        ctk.CTkButton(
            log_header,
            text="💾 Export CSV",
            width=95,
            height=26,
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color="#334155",
            hover_color="#475569",
            command=self.export_logs_csv,
        ).pack(side="right", padx=(4, 0))

        ctk.CTkButton(
            log_header,
            text="📂 Evidence Folder",
            width=120,
            height=26,
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color="#0284C7",
            hover_color="#0369A1",
            command=self.open_evidence_folder,
        ).pack(side="right")

        self.log_textbox = ctk.CTkTextbox(
            left_panel,
            fg_color="#0F172A",
            text_color="#CBD5E1",
            font=ctk.CTkFont(family="Consolas", size=11),
            corner_radius=8,
        )
        self.log_textbox.pack(fill="both", expand=True, padx=15, pady=(4, 14))
        self.log_textbox.configure(state="disabled")

        # -------------------- RIGHT PANEL (TELEMETRY & CONTROLS) --------------------
        right_panel = ctk.CTkFrame(content, fg_color="transparent")
        right_panel.pack(side="right", fill="both", expand=True)

        stats_grid = ctk.CTkFrame(right_panel, fg_color="transparent")
        stats_grid.pack(fill="x", pady=(0, 10))

        self.card_temp_val = self._create_stat_card(stats_grid, "CABIN TEMP", "24.5 °C", COLOR_ACCENT)
        self.card_gas_val = self._create_stat_card(stats_grid, "AIR GAS LEVEL", "140 ppm", COLOR_SUCCESS)
        self.card_cabin_val = self._create_stat_card(stats_grid, "CABIN STATE", "SAFE", COLOR_SUCCESS)
        self.card_score_val = self._create_stat_card(stats_grid, "SAFETY SCORE", "100%", COLOR_SUCCESS)

        # Medical Status Bar 
        med_bar = ctk.CTkFrame(right_panel, fg_color=COLOR_CARD, corner_radius=10, border_width=1, border_color="#334155")
        med_bar.pack(fill="x", pady=(0, 10))
        self.lbl_medical = ctk.CTkLabel(
            med_bar,
            text="🩺 Physiological State: Alert (Normal)  |  Air Quality: Safe (<250 ppm)",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=COLOR_SUCCESS,
        )
        self.lbl_medical.pack(pady=8)

        ctrl_card = ctk.CTkFrame(right_panel, fg_color=COLOR_CARD, corner_radius=12)
        ctrl_card.pack(fill="x", pady=(0, 10))

        ctk.CTkLabel(
            ctrl_card,
            text="🎛️ Cabin Actuators & Exhibition Simulation Controls",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).pack(anchor="w", padx=16, pady=(10, 8))

        btn_row = ctk.CTkFrame(ctrl_card, fg_color="transparent")
        btn_row.pack(fill="x", padx=16, pady=(0, 14))
        # Digital Twin Animated Cabin Window
        win_sim_frame = ctk.CTkFrame(ctrl_card, fg_color="#0F172A", corner_radius=10, height=115)
        win_sim_frame.pack(fill="x", padx=16, pady=(0, 12))
        win_sim_frame.pack_propagate(False)

        self.win_sim_canvas = ctk.CTkCanvas(
            win_sim_frame, bg="#0F172A", highlightthickness=0, height=105
        )
        self.win_sim_canvas.pack(fill="both", expand=True, padx=10, pady=5)
        self._draw_window_simulation()

        self.btn_fan = ctk.CTkButton(
            btn_row,
            text="🌀 Exhaust Fan: OFF",
            height=40,
            corner_radius=8,
            fg_color="#334155",
            hover_color="#475569",
            font=ctk.CTkFont(size=13, weight="bold"),
            command=self.toggle_fan,
        )
        self.btn_fan.pack(side="left", fill="x", expand=True, padx=(0, 6))

        self.btn_window = ctk.CTkButton(
            btn_row,
            text="🪟 Cabin Window: CLOSED",
            height=40,
            corner_radius=8,
            fg_color="#334155",
            hover_color="#475569",
            font=ctk.CTkFont(size=13, weight="bold"),
            command=self.toggle_window,
        )
        self.btn_window.pack(side="left", fill="x", expand=True, padx=6)

        self.btn_sim_gas = ctk.CTkButton(
            btn_row,
            text="⚠️ Simulate Gas Leak: OFF",
            height=40,
            corner_radius=8,
            fg_color="#7F1D1D",
            hover_color="#991B1B",
            font=ctk.CTkFont(size=13, weight="bold"),
            command=self.toggle_sim_gas,
        )
        self.btn_sim_gas.pack(side="right", fill="x", expand=True, padx=(6, 0))

        chart_card = ctk.CTkFrame(right_panel, fg_color=COLOR_CARD, corner_radius=12)
        chart_card.pack(fill="both", expand=True)

        ctk.CTkLabel(
            chart_card,
            text="📈 Real-Time Cabin Telemetry (Last 30 Readings)",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).pack(anchor="w", padx=16, pady=(10, 2))

        self.fig = Figure(figsize=(6.2, 3.6), dpi=100, facecolor=COLOR_CARD)
        self.ax1 = self.fig.add_subplot(111)
        self.ax1.set_facecolor("#0F172A")
        self.ax2 = self.ax1.twinx()

        self.canvas = FigureCanvasTkAgg(self.fig, master=chart_card)
        self.canvas.get_tk_widget().pack(fill="both", expand=True, padx=12, pady=(0, 12))
        self.update_chart()

        threading.Thread(target=self._vision_worker, daemon=True).start()
        self.refresh_telemetry_ui()

    def _create_stat_card(self, parent, title: str, initial_val: str, color: str):
        card = ctk.CTkFrame(parent, fg_color=COLOR_CARD, corner_radius=12, height=96)
        card.pack(side="left", fill="both", expand=True, padx=4)
        card.pack_propagate(False)

        ctk.CTkLabel(
            card,
            text=title,
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=COLOR_MUTED,
        ).pack(anchor="w", padx=14, pady=(12, 2))

        val_lbl = ctk.CTkLabel(
            card,
            text=initial_val,
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color=color,
        )
        val_lbl.pack(anchor="w", padx=14, pady=(0, 10))
        return val_lbl

    # --------------------------------------------------------------------------
    # AI VISION WORKER (WEBCAM + YOLOv8 + HAAR CASCADES)
    # --------------------------------------------------------------------------
    def _vision_worker(self):
        cap = cv2.VideoCapture(0)
        frame_count = 0
        phone_detected = False
        phone_boxes = []

        while self.running and self.unlocked:
            ret, frame = cap.read()
            if not ret:
                time.sleep(0.05)
                continue

            frame = cv2.flip(frame, 1)
            frame = cv2.resize(frame, (500, 360))
            frame_count += 1
            now = time.time()

            if self.yolo_model is not None and frame_count % 5 == 0:
                try:
                    results = self.yolo_model.predict(frame, classes=[67], conf=0.45, verbose=False)
                    phone_boxes = []
                    for r in results:
                        for box in r.boxes:
                            x1, y1, x2, y2 = map(int, box.xyxy[0])
                            phone_boxes.append((x1, y1, x2, y2))
                    phone_detected = len(phone_boxes) > 0
                except Exception:
                    pass

            for (x1, y1, x2, y2) in phone_boxes:
                cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 0, 255), 2)
                cv2.putText(
                    frame,
                    "PHONE DETECTED",
                    (x1, max(20, y1 - 8)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.55,
                    (0, 0, 255),
                    2,
                )

            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = self.face_cascade.detectMultiScale(gray, scaleFactor=1.15, minNeighbors=5, minSize=(85, 85))

            drowsy_alert = False
            distracted_alert = False

            if len(faces) == 0:
                if self.distracted_start is None:
                    self.distracted_start = now
                elif now - self.distracted_start > 2.0:
                    distracted_alert = True
                self.drowsy_start = None
            else:
                self.distracted_start = None
                (fx, fy, fw, fh) = max(faces, key=lambda b: b[2] * b[3])
                cv2.rectangle(frame, (fx, fy), (fx + fw, fy + fh), (56, 189, 248), 2)

                roi_y1 = fy + int(fh * 0.22)
                roi_y2 = fy + int(fh * 0.55)
                roi_gray = gray[roi_y1:roi_y2, fx : fx + fw]
                eyes = self.eye_cascade.detectMultiScale(roi_gray, scaleFactor=1.1, minNeighbors=8, minSize=(22, 22))

                for (ex, ey, ew, eh) in eyes:
                    cv2.rectangle(frame, (fx + ex, roi_y1 + ey), (fx + ex + ew, roi_y1 + ey + eh), (16, 185, 129), 2)

                if len(eyes) < 2:
                    if self.drowsy_start is None:
                        self.drowsy_start = now
                    elif now - self.drowsy_start > 0.8:
                        drowsy_alert = True
                else:
                    self.drowsy_start = None

            danger_reason = None
            if phone_detected:
                danger_reason = "PHONE USAGE DETECTED"
            elif drowsy_alert:
                danger_reason = "DROWSINESS DETECTED"
            elif distracted_alert:
                danger_reason = "DRIVER DISTRACTED"

            with self.state_lock:
                self.latest_frame = frame.copy()
                if danger_reason and self.cam_alert_active:
                    self.safety_score = max(0.0, self.safety_score - 0.8)
                else:
                    self.safety_score = min(100.0, self.safety_score + 0.25)

            if danger_reason and self.cam_alert_active:
                cv2.putText(frame, f"ALERT: {danger_reason}", (14, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.72, (0, 0, 255), 2)
                self.after(0, lambda r=danger_reason, f=frame.copy(): self.handle_hazard(r, frame_override=f))
            else:
                self.after(0, self._set_vision_safe_banner)

            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            pil_img = Image.fromarray(rgb_frame)
            imgtk = ImageTk.PhotoImage(image=pil_img)
            self.after(0, lambda img=imgtk: self._update_video_widget(img))

            time.sleep(0.03)

        cap.release()

    def _update_video_widget(self, imgtk):
        if self.unlocked and hasattr(self, "video_label") and self.video_label.winfo_exists():
            self.video_label.configure(image=imgtk, text="")
            self.video_label.image = imgtk

    def _set_vision_safe_banner(self):
        if self.unlocked and hasattr(self, "vision_status_banner") and self.vision_status_banner.winfo_exists():
            mode_txt = "DRIVER FOCUSED & ALERT" if self.cam_alert_active else "CAM ALERTS MUTED (PRESENTATION MODE)"
            self.vision_status_banner.configure(text=f"STATUS: {mode_txt}", fg_color="#064E3B", text_color="#6EE7B7")

    # --------------------------------------------------------------------------
    # HAZARD HANDLING, ACTUATORS & BLACKBOX EVIDENCE
    # --------------------------------------------------------------------------
    def handle_hazard(self, reason: str, capture_cam: bool = False, frame_override=None):
        if not self.unlocked:
            return

        if hasattr(self, "vision_status_banner") and self.vision_status_banner.winfo_exists():
            self.vision_status_banner.configure(text=f"⚠️ DANGER: {reason}", fg_color="#7F1D1D", text_color="#FCA5A5")

        self.send_serial_command("ALERT\n")
        self.trigger_voice_alert(f"Warning! {reason.lower()}. Please focus on the road.")

        now = time.time()
        if now - self.last_snapshot_time >= 3.0:
            self.last_snapshot_time = now
            snap = frame_override
            if snap is None:
                with self.state_lock:
                    snap = (
                        self.latest_frame.copy()
                        if self.latest_frame is not None
                        else np.zeros((360, 500, 3), dtype=np.uint8)
                    )

            ts_str = datetime.now().strftime("%Y%m%d_%H%M%S")
            safe_reason = reason.replace(" ", "_")
            filename = f"EVIDENCE_{ts_str}_{safe_reason}.jpg"
            filepath = os.path.join(EVIDENCE_DIR, filename)

            cv2.putText(
                snap,
                f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | {reason}",
                (10, 345),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (0, 255, 255),
                2,
            )
            cv2.imwrite(filepath, snap)
            self.log_event(f"HAZARD [{reason}] -> Snapshot saved: {filename}")

    def toggle_cam_alert(self):
        self.cam_alert_active = not self.cam_alert_active
        if self.cam_alert_active:
            self.btn_cam_alert.configure(text="Cam Alert: ACTIVE", fg_color=COLOR_SUCCESS)
            self.send_serial_command("MUTE_OFF")
            self.log_event("AI Camera Alerts set to ACTIVE.")
        else:
            self.btn_cam_alert.configure(text="Cam Alert: MUTED", fg_color=COLOR_WARNING)
            self.send_serial_command("MUTE_ON")
            self.log_event("AI Camera Alerts MUTED for presentation.")

    def toggle_fan(self):
        with self.state_lock:
            self.fan_state = "ON" if self.fan_state == "OFF" else "OFF"
            state = self.fan_state
        self.send_serial_command("FAN_ON" if state == "ON" else "FAN_OFF")
        self.log_event(f"Manual Actuator: Exhaust Fan turned {state}.")
        self.refresh_telemetry_ui()

    def toggle_window(self):
        with self.state_lock:
            self.window_state = "OPEN" if self.window_state == "CLOSED" else "CLOSED"
            state = self.window_state
        self.send_serial_command("WIN_OPEN" if state == "OPEN" else "WIN_CLOSE")
        self.log_event(f"Manual Actuator: Cabin Window set to {state}.")
        self.refresh_telemetry_ui()

    def toggle_sim_gas(self):
        with self.state_lock:
            self.sim_gas_active = not self.sim_gas_active
            active = self.sim_gas_active
        self.send_serial_command("SIM_GAS_ON" if active else "SIM_GAS_OFF")
        self.log_event(f"Simulation: Gas Leak Simulation turned {'ON' if active else 'OFF'}.")
        self.refresh_telemetry_ui()

    def refresh_telemetry_ui(self):
        if not self.unlocked or not hasattr(self, "card_temp_val"):
            return

        with self.state_lock:
            t = self.temp
            g = self.gas
            c_state = self.cabin_state
            score = self.safety_score
            f_state = self.fan_state
            w_state = self.window_state
            g_sim = self.sim_gas_active

        self.card_temp_val.configure(text=f"{t:.1f} °C", text_color=COLOR_WARNING if t > 32 else COLOR_ACCENT)
        self.card_gas_val.configure(text=f"{g} ppm", text_color=COLOR_DANGER if g > 300 else COLOR_SUCCESS)
        self.card_cabin_val.configure(text=c_state, text_color=COLOR_DANGER if c_state != "SAFE" else COLOR_SUCCESS)

        score_color = COLOR_SUCCESS if score >= 80 else (COLOR_WARNING if score >= 50 else COLOR_DANGER)
        self.card_score_val.configure(text=f"{int(round(score))}%", text_color=score_color)

        self.btn_fan.configure(
            text=f"🌀 Exhaust Fan: {f_state}",
            fg_color=COLOR_ACCENT if f_state == "ON" else "#334155",
        )
        self.btn_window.configure(
            text=f"🪟 Cabin Window: {w_state}",
            fg_color="#6366F1" if w_state == "OPEN" else "#334155",
        )
        self.btn_sim_gas.configure(
            text=f"⚠️ Simulate Gas Leak: {'ON' if g_sim else 'OFF'}",
            fg_color=COLOR_DANGER if g_sim else "#7F1D1D",
        )

        self._draw_window_simulation()
        self.update_chart()

    def _draw_window_simulation(self):
        if not hasattr(self, "win_sim_canvas") or not self.win_sim_canvas.winfo_exists():
            return

        target = 1.0 if self.window_state == "OPEN" else 0.0
        if abs(self.window_anim_pos - target) > 0.02:
            self.window_anim_pos += (target - self.window_anim_pos) * 0.35
            self.after(30, self._draw_window_simulation)
        else:
            self.window_anim_pos = target

        c = self.win_sim_canvas
        c.delete("all")
        w = max(400, c.winfo_width())
        h = 105

        # عنوان المحاكاة
        c.create_text(
            12, 16, anchor="w",
            
            text="🪟 CABIN WINDOW DIGITAL TWIN",
            fill="#94A3B8", font=("Segoe UI", 9, "bold")
        )
        status_txt = f"OPEN ({int(self.window_anim_pos * 100)}%)" if self.window_anim_pos > 0.1 else "CLOSED (0%)"
        status_col = "#38BDF8" if self.window_anim_pos > 0.1 else "#10B981"
        c.create_text(
            12, 42, anchor="w",
            text=f"Actuator Status: {status_txt}",
            fill=status_col, font=("Segoe UI", 11, "bold")
        )

        # إطار باب وشباك السيارة
        fx1, fy1, fx2, fy2 = w - 280, 8, w - 16, h - 8
        c.create_rectangle(fx1, fy1, fx2, fy2, outline="#475569", width=2, fill="#020617")

        # لوح الزجاج المتحرك (ينزل للأسفل عند الفتح)
        glass_drop = int(self.window_anim_pos * (fy2 - fy1 - 6))
        c.create_rectangle(
            fx1 + 3, fy1 + 3 + glass_drop, fx2 - 3, fy2 - 3,
            fill="#0284C7", outline="#38BDF8", width=1
        )

        # أسهم تيار الهواء عند الفتح
        if self.window_anim_pos > 0.3:
            c.create_text(
                (fx1 + fx2) // 2, fy1 + 14,
                text="≈≈ AIRFLOW ≈≈",
                fill="#6EE7B7", font=("Consolas", 9, "bold")
            )

    def update_chart(self):
        if not hasattr(self, "ax1"):
            return

        with self.state_lock:
            temps = list(self.temp_history)
            gases = list(self.gas_history)

        x_vals = list(range(len(temps)))

        self.ax1.clear()
        self.ax2.clear()

        self.ax1.set_facecolor("#0F172A")
        self.ax1.plot(x_vals, temps, color="#38BDF8", linewidth=2.2, label="Temp (°C)")
        self.ax1.set_ylabel("Temperature (°C)", color="#38BDF8", fontsize=9)
        self.ax1.tick_params(axis="y", colors="#38BDF8", labelsize=8)
        self.ax1.tick_params(axis="x", colors="#94A3B8", labelsize=8)
        self.ax1.set_ylim(15, 45)
        self.ax1.grid(True, linestyle="--", alpha=0.18, color="#94A3B8")

        self.ax2.plot(x_vals, gases, color="#F59E0B", linewidth=2.2, linestyle="-", label="Gas (ppm)")
        self.ax2.set_ylabel("Gas Concentration (ppm)", color="#F59E0B", fontsize=9)
        self.ax2.tick_params(axis="y", colors="#F59E0B", labelsize=8)
        self.ax2.set_ylim(0, 1000)

        for spine in self.ax1.spines.values():
            spine.set_color("#334155")
        for spine in self.ax2.spines.values():
            spine.set_color("#334155")
            self.fig.tight_layout()
        self.canvas.draw_idle()
        if hasattr(self, "lbl_medical") and self.lbl_medical.winfo_exists():
            is_toxic = self.gas > 250
            is_tired = getattr(self, "safety_score", 100) < 65
            air_txt = "TOXIC / HYPOXIA RISK (>250 ppm)" if is_toxic else "Safe (<250 ppm)"
            fat_txt = "High Fatigue Risk" if is_tired else "Alert (Normal)"
            med_col = COLOR_DANGER if (is_toxic or is_tired) else COLOR_SUCCESS
            self.lbl_medical.configure(
                text=f"🩺 Physiological State: {fat_txt}  |  Air Quality: {air_txt}",
                text_color=med_col,
            )

    # --------------------------------------------------------------------------
    # BLACKBOX LOGGING, FOLDER & CSV EXPORT
    # --------------------------------------------------------------------------
    def log_event(self, message: str):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        entry = f"[{timestamp}] {message}"
        self.event_logs.append((timestamp, message))

        if hasattr(self, "log_textbox") and self.log_textbox.winfo_exists():
            self.log_textbox.configure(state="normal")
            self.log_textbox.insert("end", entry + "\n")
            self.log_textbox.see("end")
            self.log_textbox.configure(state="disabled")

    def open_evidence_folder(self):
        try:
            if sys.platform.startswith("win"):
                os.startfile(EVIDENCE_DIR)
            elif sys.platform == "darwin":
                subprocess.Popen(["open", EVIDENCE_DIR])
            else:
                subprocess.Popen(["xdg-open", EVIDENCE_DIR])
        except Exception as e:
            messagebox.showerror("Folder Error", f"Could not open folder:\n{e}")

    def export_logs_csv(self):
        default_name = f"DriveGuard_Blackbox_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        save_path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            initialfile=default_name,
            filetypes=[("CSV Files", "*.csv")],
        )
        if not save_path:
            return
        try:
            with open(save_path, mode="w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["Timestamp", "Driver", "Event_Description", "Temp_C", "Gas_PPM", "Safety_Score"])
                for ts, msg in self.event_logs:
                    writer.writerow([ts, self.driver_name, msg, self.temp, self.gas, round(self.safety_score, 1)])
            self.log_event(f"Blackbox CSV exported to {os.path.basename(save_path)}.")
            messagebox.showinfo("Export Complete", f"Telemetry and event log saved to:\n{save_path}")
        except Exception as e:
            messagebox.showerror("Export Error", f"Failed to export CSV:\n{e}")

    def lock_dashboard(self):
        with self.state_lock:
            self.unlocked = False
            self.latest_frame = None
        self.build_login_screen()

    def on_closing(self):
        self.send_serial_command("STOP\n")
        self.running = False
        self.unlocked = False
        if self.serial_conn and self.serial_conn.is_open:
            try:
                self.serial_conn.close()
            except Exception:
                pass
        self.destroy()
        sys.exit(0)

if __name__ == "__main__":
    app = DriveGuardApp()
    app.mainloop()
