import customtkinter as ctk
import tkinter as tk
from tkinter import messagebox, filedialog
import cv2
from PIL import Image
from ultralytics import YOLO
import pyttsx3
import serial
import serial.tools.list_ports
import threading
import time
import csv
import os
import datetime
import winsound
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class DriveGuardApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("DriveGuard AI - Autonomous Driver & Cabin Safety")
        self.geometry("1280x780")
        self.resizable(True, True)

        # متغيرات النظام
        self.driver_name = "Driver"
        self.ser = None
        self.demo_mode = False
        self.is_running = True
        self.system_unlocked = False

        # متغيرات التحكم اليدوي ووضع العرض
        self.manual_fan = False
        self.manual_window = False
        self.presentation_mode = False

        # قراءات الحساسات
        self.temp = 25.0
        self.gas = 180
        self.fan_status = "OFF"
        self.window_status = "CLOSED"
        self.event_logs = []
        self.temp_history = [25.0] * 30
        self.gas_history = [180] * 30

        # إعداد الصوت
        try:
            self.tts_engine = pyttsx3.init()
            self.tts_engine.setProperty('rate', 165)
        except Exception:
            self.tts_engine = None
        self.last_voice_time = 0
        self.last_snap_time = 0

        # إعداد الذكاء الاصطناعي للكاميرا
        self.face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
        self.eye_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_eye.xml')
        try:
            self.yolo_model = YOLO("yolov8n.pt")
        except Exception:
            self.yolo_model = None

        # مؤقتات سلوك السائق
        self.eye_closed_start = None
        self.distracted_start = None
        self.frame_count = 0
        self.phone_detected = False
        self.current_frame = None

        self.show_login_screen()

    # ---------------- شاشة تسجيل الدخول ----------------
    def show_login_screen(self):
        self.login_frame = ctk.CTkFrame(self, corner_radius=20)
        self.login_frame.place(relx=0.5, rely=0.5, anchor="center", relwidth=0.38, relheight=0.55)

        ctk.CTkLabel(self.login_frame, text="🚘 DriveGuard AI", font=("Roboto", 30, "bold"), text_color="#3B8ED0").pack(pady=(35, 5))
        ctk.CTkLabel(self.login_frame, text="Driver Biometrics & Cabin Safety System", font=("Roboto", 13), text_color="gray").pack(pady=(0, 25))

        self.entry_driver = ctk.CTkEntry(self.login_frame, placeholder_text="Driver Name (e.g. Mai)", width=280, height=40)
        self.entry_driver.pack(pady=10)

        self.entry_user = ctk.CTkEntry(self.login_frame, placeholder_text="Username (admin)", width=280, height=40)
        self.entry_user.pack(pady=10)

        self.entry_pass = ctk.CTkEntry(self.login_frame, placeholder_text="Password (1234)", show="*", width=280, height=40)
        self.entry_pass.pack(pady=10)

        ctk.CTkButton(self.login_frame, text="UNLOCK VEHICLE", width=280, height=45, font=("Roboto", 15, "bold"),
                      fg_color="#2FA572", hover_color="#106A43", command=self.verify_login).pack(pady=25)

    def verify_login(self):
        user = self.entry_user.get().strip()
        pwd = self.entry_pass.get().strip()
        d_name = self.entry_driver.get().strip()

        if user == "admin" and pwd == "1234":
            self.driver_name = d_name if d_name else "Authorized Driver"
            self.login_frame.destroy()
            self.build_dashboard()
            self.start_threads()
        else:
            messagebox.showerror("Access Denied", "Invalid Username or Password!\nUse: admin / 1234")

    # ---------------- لوحة التحكم الرئيسية ----------------
    def build_dashboard(self):
        top_bar = ctk.CTkFrame(self, height=60, corner_radius=10)
        top_bar.pack(fill="x", padx=15, pady=(10, 5))

        ctk.CTkLabel(top_bar, text="🚘 DriveGuard AI Dashboard", font=("Roboto", 22, "bold")).pack(side="left", padx=20)
        ctk.CTkLabel(top_bar, text=f"👤 Driver: {self.driver_name}", font=("Roboto", 16, "bold"), text_color="#4CC9F0").pack(side="left", padx=20)

        ports = [p.device for p in serial.tools.list_ports.comports()] + ["DEMO MODE"]
        self.port_combo = ctk.CTkComboBox(top_bar, values=ports, width=140)
        self.port_combo.set(ports[0] if ports else "DEMO MODE")
        self.port_combo.pack(side="right", padx=10)

        self.btn_connect = ctk.CTkButton(top_bar, text="Connect & Start", fg_color="#2FA572", command=self.connect_serial)
        self.btn_connect.pack(side="right", padx=10)

        main_container = ctk.CTkFrame(self, fg_color="transparent")
        main_container.pack(fill="both", expand=True, padx=15, pady=5)

        # --- القسم الأيسر: الكاميرا + زر وضع العرض ---
        left_panel = ctk.CTkFrame(main_container, width=540, corner_radius=12)
        left_panel.pack(side="left", fill="both", expand=True, padx=(0, 8), pady=5)

        cam_header = ctk.CTkFrame(left_panel, fg_color="transparent")
        cam_header.pack(fill="x", padx=15, pady=10)
        ctk.CTkLabel(cam_header, text="📷 AI Driver Monitoring", font=("Roboto", 18, "bold")).pack(side="left")

        self.btn_pres_mode = ctk.CTkButton(
            cam_header, text="🔔 Cam Alert: ACTIVE", width=175, height=32,
            font=("Roboto", 13, "bold"), fg_color="#2FA572", hover_color="#106A43",
            command=self.toggle_presentation_mode
        )
        self.btn_pres_mode.pack(side="right")

        self.cam_label = ctk.CTkLabel(left_panel, text="Starting Camera...", width=500, height=370, fg_color="#111111", corner_radius=10)
        self.cam_label.pack(padx=15, pady=5)

        self.ai_status_label = ctk.CTkLabel(left_panel, text="AI Status: Initializing...", font=("Roboto", 18, "bold"), text_color="#2FA572")
        self.ai_status_label.pack(pady=15)

        # --- القسم الأيمن: القراءات + التحكم اليدوي + الرسم + السجل ---
        right_panel = ctk.CTkFrame(main_container, corner_radius=12)
        right_panel.pack(side="right", fill="both", expand=True, padx=(8, 0), pady=5)

        cards_frame = ctk.CTkFrame(right_panel, fg_color="transparent")
        cards_frame.pack(fill="x", padx=10, pady=(10, 5))

        self.card_temp = self.create_stat_card(cards_frame, "🌡️ Temperature", "25.0 °C", "#F77F00")
        self.card_gas = self.create_stat_card(cards_frame, "💨 Cabin Gas", "180 ppm", "#4CC9F0")
        self.card_sys = self.create_stat_card(cards_frame, "🛡️ Cabin Status", "SAFE", "#2FA572")

        # شريط التحكم اليدوي بالهاردوير (المروحة والشباك)
        manual_frame = ctk.CTkFrame(right_panel, corner_radius=10, border_width=1, border_color="#3A3A3A")
        manual_frame.pack(fill="x", padx=15, pady=5)

        ctk.CTkLabel(manual_frame, text="🎛️ Manual Control:", font=("Roboto", 13, "bold"), text_color="#CCCCCC").pack(side="left", padx=12, pady=8)

        self.btn_manual_fan = ctk.CTkButton(
            manual_frame, text="🌀 Fan: OFF", width=155, height=32,
            font=("Roboto", 13, "bold"), fg_color="#444444", hover_color="#555555",
            command=self.toggle_manual_fan
        )
        self.btn_manual_fan.pack(side="left", padx=8, pady=8)

        self.btn_manual_win = ctk.CTkButton(
            manual_frame, text="🪟 Window: CLOSED", width=175, height=32,
            font=("Roboto", 13, "bold"), fg_color="#444444", hover_color="#555555",
            command=self.toggle_manual_window
        )
        self.btn_manual_win.pack(side="left", padx=8, pady=8)

        chart_frame = ctk.CTkFrame(right_panel, height=195, corner_radius=10)
        chart_frame.pack(fill="x", padx=15, pady=5)
        self.setup_chart(chart_frame)

        ctrl_frame = ctk.CTkFrame(right_panel, fg_color="transparent")
        ctrl_frame.pack(fill="x", padx=15, pady=5)

        ctk.CTkButton(ctrl_frame, text="📸 Capture Snapshot", fg_color="#0088CC",
                      command=lambda: self.save_evidence("Manual Emergency Snapshot", force=True)).pack(side="left", padx=5)
        ctk.CTkButton(ctrl_frame, text="📂 Evidence Folder", fg_color="#2FA572",
                      command=self.open_evidence_folder).pack(side="left", padx=5)
        ctk.CTkButton(ctrl_frame, text="💾 Export CSV", fg_color="#555555",
                      command=self.export_csv).pack(side="right", padx=5)

        self.log_box = ctk.CTkTextbox(right_panel, height=120, font=("Consolas", 12))
        self.log_box.pack(fill="both", expand=True, padx=15, pady=(5, 12))
        self.log_event(f"Driver '{self.driver_name}' logged in successfully.")

    # ---------------- دوال التحكم اليدوي ووضع العرض ----------------
    def toggle_presentation_mode(self):
        self.presentation_mode = not self.presentation_mode
        if self.presentation_mode:
            self.btn_pres_mode.configure(text="🔇 Cam Alert: MUTED", fg_color="#F77F00", hover_color="#C96500")
            self.log_event("Presentation Mode ON: Camera alerts & buzzer muted.")
            self.send_serial_cmd("MUTE_ON")
        else:
            self.btn_pres_mode.configure(text="🔔 Cam Alert: ACTIVE", fg_color="#2FA572", hover_color="#106A43")
            self.eye_closed_start = None
            self.distracted_start = None
            self.log_event("Presentation Mode OFF: Camera monitoring active.")
            self.send_serial_cmd("MUTE_OFF")

    def toggle_manual_fan(self):
        self.manual_fan = not self.manual_fan
        if self.manual_fan:
            self.btn_manual_fan.configure(text="🌀 Fan: ON", fg_color="#0088CC", hover_color="#006699")
            self.log_event("Manual Override: Cooling Fan turned ON.")
            self.send_serial_cmd("FAN_ON")
        else:
            self.btn_manual_fan.configure(text="🌀 Fan: OFF", fg_color="#444444", hover_color="#555555")
            self.log_event("Manual Override: Cooling Fan turned OFF.")
            self.send_serial_cmd("FAN_OFF")
             
    def toggle_manual_window(self):
        self.manual_window = not self.manual_window
        if self.manual_window:
            self.btn_manual_win.configure(text="🪟 Window: OPEN", fg_color="#0088CC", hover_color="#006699")
            self.log_event("Manual Override: Cabin Window OPENED.")
            self.send_serial_cmd("WIN_OPEN")
        else:
            self.btn_manual_win.configure(text="🪟 Window: CLOSED", fg_color="#444444", hover_color="#555555")
            self.log_event("Manual Override: Cabin Window CLOSED.")
            self.send_serial_cmd("WIN_CLOSE")

    def send_serial_cmd(self, cmd_str):
        if self.ser and self.ser.is_open:
            try:
                self.ser.write(f"{cmd_str}\n".encode('utf-8'))
            except Exception:
                pass

    def create_stat_card(self, parent, title, val, color):
        card = ctk.CTkFrame(parent, corner_radius=10, border_width=1, border_color="#333333")
        card.pack(side="left", fill="both", expand=True, padx=5)
        ctk.CTkLabel(card, text=title, font=("Roboto", 13), text_color="gray").pack(pady=(6, 2))
        lbl = ctk.CTkLabel(card, text=val, font=("Roboto", 20, "bold"), text_color=color)
        lbl.pack(pady=(2, 8))
        return lbl

    def setup_chart(self, parent):
        plt.style.use('dark_background')
        self.fig, self.ax1 = plt.subplots(figsize=(5.5, 1.85), dpi=100)
        self.fig.patch.set_facecolor('#2B2B2B')
        self.ax1.set_facecolor('#1E1E1E')
        self.ax2 = self.ax1.twinx()

        self.line_temp, = self.ax1.plot(self.temp_history, color='#F77F00', linewidth=2, label='Temp (°C)')
        self.line_gas, = self.ax2.plot(self.gas_history, color='#4CC9F0', linewidth=2, label='Gas')

        self.ax1.set_ylim(15, 50)
        self.ax2.set_ylim(0, 1000)
        self.ax1.tick_params(axis='y', colors='#F77F00', labelsize=8)
        self.ax2.tick_params(axis='y', colors='#4CC9F0', labelsize=8)
        self.ax1.set_xticks([])
        self.ax1.set_title("Live Telemetry: Temperature & Gas", fontsize=9, color="white")
        self.fig.tight_layout()

        self.canvas = FigureCanvasTkAgg(self.fig, master=parent)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)

    # ---------------- الاتصال بالأردوينو ----------------
    def connect_serial(self):
        selected = self.port_combo.get()
        if selected == "DEMO MODE":
            self.demo_mode = True
            self.system_unlocked = True
            self.log_event("Connected in DEMO MODE. Vehicle Unlocked.")
            self.speak_alert("System unlocked in demo mode. Drive safely.")
            return

        try:
            if self.ser and self.ser.is_open:
                self.ser.close()
            self.ser = serial.Serial(selected, 9600, timeout=1)
            time.sleep(2)
            self.ser.write(b"START\n")
            self.demo_mode = False
            self.system_unlocked = True
            self.log_event(f"Connected to {selected}. Sent START command to vehicle.")
            self.speak_alert(f"Welcome {self.driver_name}. Vehicle engine started.")
        except Exception as e:
            messagebox.showerror("Connection Error", f"Could not open {selected}:\n{e}")

    def send_arduino_alert(self):
        if self.ser and self.ser.is_open:
            try:
                self.ser.write(b"ALERT\n")
            except Exception:
                pass

    # ---------------- التنبيه الصوتي والصندوق الأسود ----------------
    def speak_alert(self, text):
        if time.time() - self.last_voice_time < 4.0:
            return
        self.last_voice_time = time.time()
        def _run():
            try:
                if self.tts_engine:
                    self.tts_engine.say(text)
                    self.tts_engine.runAndWait()
                else:
                    winsound.Beep(1000, 450)
            except Exception:
                pass
        threading.Thread(target=_run, daemon=True).start()

    def save_evidence(self, caption, force=False):
        if not force and (time.time() - self.last_snap_time < 8):
            return
        self.last_snap_time = time.time()
        try:
            os.makedirs("Emergency_Evidence", exist_ok=True)
            if self.current_frame is not None:
                snap = self.current_frame.copy()
                ts_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                cv2.rectangle(snap, (0, 0), (snap.shape[1], 65), (0, 0, 180), -1)
                cv2.putText(snap, f"ALERT: {caption}", (15, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
                cv2.putText(snap, f"Driver: {self.driver_name} | {ts_str}", (15, 55), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (220, 220, 220), 1)
                fname = f"Emergency_Evidence/Alert_{datetime.datetime.now().strftime('%H%M%S')}.jpg"
                cv2.imwrite(fname, snap)
                self.log_event(f"📸 Blackbox Snapshot saved: {fname}")
        except Exception as e:
            self.log_event(f"Snapshot error: {e}")

    def open_evidence_folder(self):
        os.makedirs("Emergency_Evidence", exist_ok=True)
        os.startfile("Emergency_Evidence")

    def log_event(self, msg):
        ts = datetime.datetime.now().strftime("%H:%M:%S")
        line = f"[{ts}] {msg}"
        self.event_logs.append([ts, self.driver_name, msg])
        self.after(0, lambda: (self.log_box.insert("end", line + "\n"), self.log_box.see("end")))

    def export_csv(self):
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV files", "*.csv")])
        if path:
            with open(path, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["Time", "Driver", "Event"])
                writer.writerows(self.event_logs)
            messagebox.showinfo("Exported", "Event log saved successfully!")

    # ---------------- خيوط القراءة والكاميرا ----------------
    def start_threads(self):
        threading.Thread(target=self.serial_loop, daemon=True).start()
        threading.Thread(target=self.camera_loop, daemon=True).start()

    def serial_loop(self):
        while self.is_running:
            if self.ser and self.ser.is_open and self.ser.in_waiting:
                try:
                    line = self.ser.readline().decode('utf-8', errors='ignore').strip()
                    if line.startswith("DATA,"):
                        parts = line.split(",")
                        if len(parts) >= 7:
                            self.temp = float(parts[1])
                            self.gas = int(parts[2])
                            self.fan_status = parts[4]
                            self.window_status = parts[5]
                            self.update_telemetry_ui()
                except Exception:
                    pass
            elif self.demo_mode:
                self.update_telemetry_ui()
            time.sleep(0.3)

    def update_telemetry_ui(self):
        self.temp_history.append(self.temp)
        self.temp_history.pop(0)
        self.gas_history.append(self.gas)
        self.gas_history.pop(0)

        status_text = "SAFE"
        status_color = "#2FA572"

        if self.gas > 450:
            status_text = "GAS! WIN OPEN"
            status_color = "#E63946"
            self.speak_alert("Warning! High gas detected. Opening cabin window.")
            self.save_evidence(f"High Cabin Gas ({self.gas})! Window opened.")
        elif self.temp > 31.0:
            status_text = "HOT! FAN ON"
            status_color = "#E63946"
            self.speak_alert("High temperature detected. Cooling fan activated.")
        elif self.temp >= 28.0:
            status_text = "TEMP WARNING"
            status_color = "#F77F00"
        elif self.manual_fan or self.manual_window:
            status_text = "MANUAL MODE"
            status_color = "#0088CC"

        def _ui():
            self.card_temp.configure(text=f"{self.temp:.1f} °C")
            self.card_gas.configure(text=f"{self.gas} ppm")
            self.card_sys.configure(text=status_text, text_color=status_color)

            self.line_temp.set_ydata(self.temp_history)
            self.line_gas.set_ydata(self.gas_history)
            self.canvas.draw_idle()

        self.after(0, _ui)

    def camera_loop(self):
        cap = cv2.VideoCapture(0)
        while self.is_running:
            ret, frame = cap.read()
            if not ret:
                time.sleep(0.1)
                continue

            frame = cv2.flip(frame, 1)
            self.current_frame = frame.copy()
            self.frame_count += 1

            # 1. كشف الهاتف المحمول كل 5 إطارات
            if self.yolo_model and self.frame_count % 5 == 0:
                results = self.yolo_model(frame, verbose=False, conf=0.45)
                found_phone = False
                for r in results:
                    for box in r.boxes:
                        if int(box.cls[0]) == 67:  # 67 = cell phone
                            found_phone = True
                            x1, y1, x2, y2 = map(int, box.xyxy[0])
                            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 0, 255), 2)
                            cv2.putText(frame, "PHONE DETECTED", (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
                self.phone_detected = found_phone

            # 2. تحليل الوجه والعينين والالتفات باستخدام OpenCV
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = self.face_cascade.detectMultiScale(gray, 1.2, 5, minSize=(100, 100))
            alert_msg = "Driver Focused & Safe"
            alert_col = "#2FA572"
            danger_triggered = False

            if len(faces) > 0:
                self.distracted_start = None
                (fx, fy, fw, fh) = faces[0]
                cv2.rectangle(frame, (fx, fy), (fx + fw, fy + fh), (47, 165, 114), 2)

                roi_gray = gray[fy + int(fh * 0.15):fy + int(fh * 0.55), fx:fx + fw]
                eyes = self.eye_cascade.detectMultiScale(roi_gray, scaleFactor=1.15, minNeighbors=8, minSize=(22, 22))

                for (ex, ey, ew, eh) in eyes:
                    cv2.rectangle(frame, (fx + ex, fy + int(fh * 0.15) + ey),
                                  (fx + ex + ew, fy + int(fh * 0.15) + ey + eh), (0, 255, 0), 2)

                if len(eyes) == 0:
                    if self.eye_closed_start is None:
                        self.eye_closed_start = time.time()
                    elif time.time() - self.eye_closed_start > 1.2:
                        alert_msg = "⚠️ DROWSINESS! WAKE UP!"
                        alert_col = "#E63946"
                        danger_triggered = True
                else:
                    self.eye_closed_start = None
            else:
                if self.distracted_start is None:
                    self.distracted_start = time.time()
                elif time.time() - self.distracted_start > 2.0:
                    alert_msg = "⚠️ DISTRACTED! LOOK AT ROAD!"
                    alert_col = "#E63946"
                    danger_triggered = True

            if self.phone_detected:
                alert_msg = "⚠️ PHONE USAGE DETECTED!"
                alert_col = "#E63946"
                danger_triggered = True

            # تطبيق وضع العرض (كتم الإنذارات الصوتية والأردوينو أثناء الشرح)
            if self.presentation_mode:
                alert_msg = "🎤 Presentation Mode (Alerts Muted)"
                alert_col = "#F77F00"
            elif danger_triggered:
                if "DROWSINESS" in alert_msg:
                    self.speak_alert("Wake up! Drowsiness detected!")
                    self.save_evidence("Driver Drowsiness Detected!")
                elif "DISTRACTED" in alert_msg:
                    self.speak_alert("Please focus on the road!")
                elif "PHONE" in alert_msg:
                    self.speak_alert("Put your phone away and focus on driving!")
                    self.save_evidence("Driver Using Mobile Phone!")
                self.send_arduino_alert()

            # عرض الصورة في الواجهة
            img_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            img_pil = Image.fromarray(img_rgb).resize((500, 360))
            img_tk = ctk.CTkImage(light_image=img_pil, dark_image=img_pil, size=(500, 360))

            self.after(0, lambda i=img_tk, m=alert_msg, c=alert_col: (
                self.cam_label.configure(image=i, text=""),
                self.ai_status_label.configure(text=m, text_color=c)
            ))
            time.sleep(0.02)

        cap.release()

if __name__ == "__main__":
    app = DriveGuardApp()
    app.mainloop()
