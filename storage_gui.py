#!/usr/bin/env python3
import sys, psutil, subprocess, time, json, os
from PyQt6.QtWidgets import QApplication, QWidget, QVBoxLayout, QLabel, QProgressBar, QGridLayout, QFrame, QHBoxLayout, QSizePolicy
from PyQt6.QtCore import QTimer, Qt, QThread, pyqtSignal

# --- WORKER THREAD FOR CLOUD API ---
class CloudWorker(QThread):
    update_signal = pyqtSignal(dict)
    def run(self):
        remotes = ["gdrive:", "dropbox:", "onedrive:"]
        results = {}
        for r in remotes:
            try:
                cmd = ["rclone", "about", r, "--json"]
                output = subprocess.check_output(cmd, stderr=subprocess.DEVNULL).decode('utf-8')
                results[r] = json.loads(output)
            except:
                results[r] = None
        self.update_signal.emit(results)

class SingularityNOC(QWidget):
    def __init__(self):
        super().__init__()
        self.last_net = psutil.net_io_counters()
        self.last_time = time.time()
        self.start_net = psutil.net_io_counters() 
        self.initUI()
        
        # Cloud Worker Setup
        self.cloud_thread = CloudWorker()
        self.cloud_thread.update_signal.connect(self.update_cloud_ui)
        self.cloud_timer = QTimer()
        self.cloud_timer.timeout.connect(self.fetch_cloud_data)
        self.cloud_timer.start(30000) 
        self.fetch_cloud_data() 
        
    def initUI(self):
        screen = QApplication.primaryScreen().availableGeometry()
        h = int(screen.height() * 0.92) 
        w = 660 
        
        self.setWindowTitle('SINGULARITY NOC v5.2 [HEARTBEAT EDITION]')
        self.setMinimumSize(550, 750)
        self.resize(w, h)
        self.move(100, int((screen.height() - h) / 2))

        self.setStyleSheet("""
            QWidget { background-color: #0A0A0A; color: #00FFCC; font-family: 'Consolas', monospace; font-size: 12px; }
            QLabel { font-weight: bold; }
            QProgressBar { border: 1px solid #333; border-radius: 2px; text-align: center; color: white; background-color: #1a1a1a; min-height: 18px;}
            QProgressBar::chunk { background-color: #00d4aa; }
            QFrame { border: 1px solid #333; margin-top: 8px; margin-bottom: 4px; }
        """)
        
        self.layout = QVBoxLayout()
        self.layout.setContentsMargins(12, 12, 12, 12)
        self.layout.setSpacing(4) 
        
        # --- 1. SYSTEM VITALS ---
        self.add_header("SYSTEM VITALS")
        self.cpu_bar = self.add_metric_row("CPU Load")
        self.ram_bar = self.add_metric_row("RAM Usage")
        self.swap_bar = self.add_metric_row("Swap Mem")

        # --- 2. NETWORK TELEMETRY ---
        self.add_header("NETWORK OPERATIONS")
        net_grid = QGridLayout()
        self.up_speed_lbl = QLabel("UP: 0.00 MB/s")
        self.down_speed_lbl = QLabel("DOWN: 0.00 MB/s")
        self.total_up_lbl = QLabel("Tx Session: 0 GB")
        self.total_down_lbl = QLabel("Rx Session: 0 GB")
        self.ping_lbl = QLabel("LATENCY: -- ms")
        self.wifi_lbl = QLabel("SIGNAL: --")
        
        self.up_speed_lbl.setStyleSheet("color: #FF5555;")
        self.down_speed_lbl.setStyleSheet("color: #55FF55;")
        self.ping_lbl.setStyleSheet("color: #FFFF55;")
        
        net_grid.addWidget(self.up_speed_lbl, 0, 0); net_grid.addWidget(self.down_speed_lbl, 0, 1)
        net_grid.addWidget(self.total_up_lbl, 1, 0); net_grid.addWidget(self.total_down_lbl, 1, 1)
        net_grid.addWidget(self.ping_lbl, 2, 0); net_grid.addWidget(self.wifi_lbl, 2, 1)
        self.layout.addLayout(net_grid)

        # --- 3. STORAGE CLUSTER ---
        self.add_header("STORAGE CLUSTER")
        self.bars = {}
        drives = [
            ("Internal NVMe", "/", False),
            ("WD Black HDD", "/home/tsann/WD_HDD", True),
            ("WD Black SSD", "/home/tsann/WD_SSD", True),
            ("NAS Storage (10TB)", "/mnt/NAS_S_Drive", True),
            ("1337PC D-Drive", "/mnt/1337PC_D", True)
        ]
        for name, path, is_net in drives:
            self.bars[name] = self.add_storage_row(name, path, is_net)

        # --- 4. CLOUD CLUSTER ---
        self.add_header("CLOUD CLUSTER")
        self.cloud_bars = {}
        clouds = [("Google Drive", "gdrive:"), ("Dropbox", "dropbox:"), ("OneDrive", "onedrive:")]
        for name, remote in clouds:
            self.cloud_bars[remote] = self.add_cloud_row(name)

        # --- 5. RCLONE HEARTBEAT ---
        self.add_header("RCLONE HEARTBEAT")
        self.heartbeat_lbl = QLabel("Scanning log...")
        self.heartbeat_lbl.setStyleSheet("color: #00FFCC; font-size: 10px; background-color: #111; padding: 5px;")
        self.heartbeat_lbl.setWordWrap(True)
        self.layout.addWidget(self.heartbeat_lbl)

        # --- 6. STATUS ---
        status_layout = QHBoxLayout()
        self.mouse_status = QLabel("MOUSE: --")
        self.doorstopper_status = QLabel("DOORSTOPPER: --")
        status_layout.addWidget(self.mouse_status)
        status_layout.addWidget(self.doorstopper_status)
        self.layout.addLayout(status_layout)
        
        self.layout.addStretch()
        self.setLayout(self.layout)
        
        self.timer = QTimer()
        self.timer.timeout.connect(self.refresh_stats)
        self.timer.start(1000)

    def fetch_cloud_data(self):
        if not self.cloud_thread.isRunning(): self.cloud_thread.start()

    def update_cloud_ui(self, results):
        for remote, data in results.items():
            if remote in self.cloud_bars:
                w = self.cloud_bars[remote]
                if data:
                    t, u = data.get('total', 1), data.get('used', 0)
                    pct = (u / t) * 100
                    w["bar"].setValue(int(pct))
                    w["det"].setText(f"{u/(2**30):.1f} / {t/(2**30):.1f} GB")
                else: w["det"].setText("OFFLINE")

    def add_header(self, text):
        self.layout.addWidget(QLabel(f"══ {text} ══"))
        line = QFrame(); line.setFrameShape(QFrame.Shape.HLine); self.layout.addWidget(line)

    def add_metric_row(self, label):
        box = QHBoxLayout(); lbl = QLabel(label); lbl.setFixedWidth(80)
        bar = QProgressBar(); val = QLabel("0%"); val.setFixedWidth(60); val.setAlignment(Qt.AlignmentFlag.AlignRight)
        box.addWidget(lbl); box.addWidget(bar); box.addWidget(val); self.layout.addLayout(box)
        return {"bar": bar, "label": val}

    def add_storage_row(self, name, path, is_net):
        self.layout.addWidget(QLabel(name))
        bar = QProgressBar(); bar.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.layout.addWidget(bar)
        det = QLabel("..."); det.setStyleSheet("color: #888; font-size: 10px;"); det.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.layout.addWidget(det)
        return {"bar": bar, "detail": det, "path": path, "is_net": is_net}

    def add_cloud_row(self, name):
        box = QHBoxLayout(); lbl = QLabel(name); lbl.setFixedWidth(100)
        bar = QProgressBar(); bar.setStyleSheet("QProgressBar::chunk { background-color: #0088FF; }")
        det = QLabel("..."); det.setFixedWidth(140); det.setAlignment(Qt.AlignmentFlag.AlignRight)
        box.addWidget(lbl); box.addWidget(bar); box.addWidget(det); self.layout.addLayout(box)
        return {"bar": bar, "det": det}

    def refresh_stats(self):
        # VITALS
        cpu, ram, swp = psutil.cpu_percent(), psutil.virtual_memory(), psutil.swap_memory()
        self.cpu_bar["bar"].setValue(int(cpu)); self.cpu_bar["label"].setText(f"{cpu}%")
        self.ram_bar["bar"].setValue(int(ram.percent)); self.ram_bar["label"].setText(f"{ram.percent}%")
        self.swap_bar["bar"].setValue(int(swp.percent)); self.swap_bar["label"].setText(f"{swp.percent}%")

        # NETWORK
        curr = psutil.net_io_counters()
        dt = time.time() - self.last_time
        if dt > 0:
            up, dw = (curr.bytes_sent - self.last_net.bytes_sent)/dt/1048576, (curr.bytes_recv - self.last_net.bytes_recv)/dt/1048576
            self.up_speed_lbl.setText(f"UP: {up:.2f} MB/s"); self.down_speed_lbl.setText(f"DOWN: {dw:.2f} MB/s")
            self.total_up_lbl.setText(f"Tx: {(curr.bytes_sent-self.start_net.bytes_sent)/(1024**3):.2f} GB")
            self.total_down_lbl.setText(f"Rx: {(curr.bytes_recv-self.start_net.bytes_recv)/(1024**3):.2f} GB")
        self.last_net, self.last_time = curr, time.time()

        # PING & WIFI
        try:
            p = subprocess.getoutput("ping -c 1 -W 1 192.168.0.1 | grep 'time=' | awk -F'time=' '{print $2}'").split()[0]
            self.ping_lbl.setText(f"LATENCY: {p} ms")
        except: self.ping_lbl.setText("LATENCY: --")
        
        try:
            iw = subprocess.getoutput("grep wlan0 /proc/net/wireless | awk '{print $3}'").replace('.', '')
            self.wifi_lbl.setText(f"SIGNAL: {int(iw) if iw.isdigit() else 0}%")
        except: self.wifi_lbl.setText("SIGNAL: LAN")

        # STORAGE
        for n, d in self.bars.items():
            if d["is_net"] and subprocess.call(["cmd.exe", "/c", "exit"] if __import__("os").name == "nt" else ["mountpoint", "-q", d["path"]]) != 0:
                d["bar"].setValue(0); d["detail"].setText("UNMOUNTED")
                continue
            try:
                u = psutil.disk_usage(d["path"])
                d["bar"].setValue(int(u.percent))
                d["detail"].setText(f"{u.used/(2**30):.1f} / {u.total/(2**30):.1f} GiB")
            except: d["bar"].setValue(0)

        # HEARTBEAT
        try:
            hb = subprocess.check_output(["tail", "-n", "2", "/home/tsann/rclone_move.log"]).decode('utf-8')
            self.heartbeat_lbl.setText(hb if hb else "Waiting for rclone...")
        except: self.heartbeat_lbl.setText("Log not found.")

        # STATUS
        bt = subprocess.getoutput("bluetoothctl info | grep 'Connected: yes'")
        self.mouse_status.setText(f"MOUSE: {'ON' if 'yes' in bt else 'OFF'}")
        
        ds = subprocess.getoutput("systemctl is-active sleep.target")
        is_ds = "inactive" in ds or "masked" in subprocess.getoutput("systemctl status sleep.target")
        self.doorstopper_status.setText(f"DOORSTOP: {'ACTIVE' if is_ds else 'OFF'}")
        self.doorstopper_status.setStyleSheet(f"color: {'#00FFCC' if is_ds else '#FF3333'};")

if __name__ == '__main__':
    app = QApplication(sys.argv); ex = SingularityNOC(); ex.show(); sys.exit(app.exec())
