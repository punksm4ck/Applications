import sys, psutil, subprocess, time
from PyQt6.QtWidgets import QApplication, QWidget, QVBoxLayout, QLabel, QProgressBar, QGridLayout, QFrame, QHBoxLayout
from PyQt6.QtCore import QTimer, Qt

class SingularityNOC(QWidget):
    def __init__(self):
        super().__init__()
        # State variables for calculating network speed
        self.last_net = psutil.net_io_counters()
        self.last_time = time.time()
        self.initUI()
        
    def initUI(self):
        # --- DYNAMIC GEOMETRY SETUP ---
        # Get the primary screen dimensions
        screen_geometry = QApplication.primaryScreen().availableGeometry()
        screen_height = screen_geometry.height()
        
        # Calculate 90% vertical span
        new_height = int(screen_height * 0.90)
        new_width = 610  # 10px wider than previous 600
        
        self.setWindowTitle('SINGULARITY NOC v3.1 [ENTERPRISE]')
        self.setFixedSize(new_width, new_height)
        
        # Center the window vertically on launch
        self.move(100, int((screen_height - new_height) / 2))

        self.setStyleSheet("""
            QWidget { background-color: #0A0A0A; color: #00FFCC; font-family: 'Consolas', monospace; font-size: 13px; }
            QLabel { font-weight: bold; }
            QProgressBar { border: 1px solid #333; border-radius: 2px; text-align: center; color: white; background-color: #1a1a1a; min-height: 18px;}
            QProgressBar::chunk { background-color: #00d4aa; }
            QFrame { border: 1px solid #333; margin-top: 15px; margin-bottom: 5px; }
        """)
        
        self.layout = QVBoxLayout()
        self.layout.setSpacing(5) # Tighten layout to fit more data if needed
        
        # --- SECTION 1: SYSTEM VITALS ---
        self.add_header("SYSTEM VITALS")
        self.cpu_bar = self.add_metric_row("CPU Load")
        self.ram_bar = self.add_metric_row("RAM Usage")
        self.swap_bar = self.add_metric_row("Swap Mem")

        # --- SECTION 2: NETWORK TELEMETRY ---
        self.add_header("NETWORK TELEMETRY (eth0)")
        net_layout = QGridLayout()
        self.up_speed_lbl = QLabel("UPLOAD:   Wait...")
        self.down_speed_lbl = QLabel("DOWNLOAD: Wait...")
        self.ping_lbl = QLabel("LATENCY:  Wait...")
        
        # Styling network text for visibility
        self.up_speed_lbl.setStyleSheet("color: #FF5555; font-size: 14px;")   # Red for Upload
        self.down_speed_lbl.setStyleSheet("color: #55FF55; font-size: 14px;") # Green for Download
        self.ping_lbl.setStyleSheet("color: #FFFF55; font-size: 14px;")       # Yellow for Latency
        
        net_layout.addWidget(self.up_speed_lbl, 0, 0)
        net_layout.addWidget(self.down_speed_lbl, 0, 1)
        net_layout.addWidget(self.ping_lbl, 1, 0)
        self.layout.addLayout(net_layout)

        # --- SECTION 3: STORAGE CLUSTER ---
        self.add_header("STORAGE CLUSTER")
        self.bars = {}
        # Define drives to monitor
        drives = [
            ("Internal NVMe", "/"),
            ("WD Black HDD", "/home/tsann/WD_HDD"),
            ("WD Black SSD", "/home/tsann/WD_SSD"),
            ("NAS Storage", "/mnt/NAS_Sets"),
            ("1337PC D-Drive", "/mnt/1337PC_D")
        ]
        
        for name, path in drives:
            self.bars[name] = self.add_storage_row(name, path)

        # --- SECTION 4: DEVICE STATUS ---
        self.add_header("PERIPHERALS & JOBS")
        self.mouse_status = QLabel("HP MOUSE: SCANNING...")
        self.mouse_status.setStyleSheet("font-size: 14px;")
        self.cloud_status = QLabel("RCLONE JOB: SCANNING...")
        self.cloud_status.setStyleSheet("font-size: 14px;")
        
        self.layout.addWidget(self.mouse_status)
        self.layout.addWidget(self.cloud_status)
        
        # Add a stretcher at the bottom to push everything up neatly
        self.layout.addStretch()

        self.setLayout(self.layout)
        
        # Timer: 1000ms (1 second) updates for accurate speed calculation
        self.timer = QTimer()
        self.timer.timeout.connect(self.refresh_stats)
        self.timer.start(1000)

    def add_header(self, text):
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        self.layout.addWidget(QLabel(f"══ {text} ══"))
        self.layout.addWidget(line)
        
    def add_metric_row(self, label_text):
        container = QHBoxLayout()
        lbl = QLabel(label_text)
        lbl.setFixedWidth(90)
        bar = QProgressBar()
        val_lbl = QLabel("0%")
        val_lbl.setFixedWidth(65)
        val_lbl.setAlignment(Qt.AlignmentFlag.AlignRight)
        
        container.addWidget(lbl)
        container.addWidget(bar)
        container.addWidget(val_lbl)
        self.layout.addLayout(container)
        return {"bar": bar, "label": val_lbl}

    def add_storage_row(self, name, path):
        # Name Label
        self.layout.addWidget(QLabel(name))
        
        # Bar with Text overlay
        bar = QProgressBar()
        self.layout.addWidget(bar)
        
        # Detail Text (GB used / Total)
        detail_lbl = QLabel("Calculating...")
        detail_lbl.setStyleSheet("color: #888; font-size: 11px; margin-bottom: 8px;")
        detail_lbl.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.layout.addWidget(detail_lbl)
        
        return {"bar": bar, "detail": detail_lbl, "path": path}

    def format_bytes(self, size):
        # Convert bytes to GiB or TiB
        power = 2**30 # 1024**3 (GiB)
        n = size / power
        if n > 1024:
            return f"{n/1024:.2f} TiB"
        return f"{n:.2f} GiB"

    def refresh_stats(self):
        # 1. System Vitals
        cpu = psutil.cpu_percent()
        ram = psutil.virtual_memory()
        swap = psutil.swap_memory()
        
        self.update_metric(self.cpu_bar, cpu)
        self.update_metric(self.ram_bar, ram.percent, f"{ram.used >> 20}MB / {ram.total >> 20}MB")
        self.update_metric(self.swap_bar, swap.percent)

        # 2. Network Speed (Real-time calculation)
        curr_net = psutil.net_io_counters()
        curr_time = time.time()
        time_delta = curr_time - self.last_time
        
        if time_delta > 0:
            up_bytes = curr_net.bytes_sent - self.last_net.bytes_sent
            down_bytes = curr_net.bytes_recv - self.last_net.bytes_recv
            
            up_speed = up_bytes / time_delta / (1024*1024) # MB/s
            down_speed = down_bytes / time_delta / (1024*1024) # MB/s
            
            self.up_speed_lbl.setText(f"UPLOAD:   {up_speed:.2f} MB/s")
            self.down_speed_lbl.setText(f"DOWNLOAD: {down_speed:.2f} MB/s")
            
        self.last_net = curr_net
        self.last_time = curr_time
        
        # Ping Latency check
        try:
            ping = subprocess.getoutput("ping -c 1 -W 1 192.168.0.1 | grep 'time=' | awk -F'time=' '{print $2}'").split()[0]
            self.ping_lbl.setText(f"LATENCY:  {ping} ms")
        except:
            self.ping_lbl.setText("LATENCY:  TIMEOUT")

        # 3. Storage Cluster
        for name, data in self.bars.items():
            try:
                usage = psutil.disk_usage(data["path"])
                data["bar"].setValue(int(usage.percent))
                
                # Enterprise formatting: 120.5 GiB / 931.5 GiB (12% Free)
                # Calculate free space in GiB for display
                free_gib = usage.free / (2**30)
                text = f"{self.format_bytes(usage.used)} / {self.format_bytes(usage.total)}  ({free_gib:.2f} GiB Free)"
                data["detail"].setText(text)
                
                # Color Coding
                if usage.percent > 90:
                    data["bar"].setStyleSheet("QProgressBar::chunk { background-color: #FF3333; }")
                else:
                    data["bar"].setStyleSheet("QProgressBar::chunk { background-color: #00d4aa; }")
            except:
                data["bar"].setValue(0)
                data["detail"].setText("OFFLINE / UNMOUNTED")

        # 4. Device Status
        bt = subprocess.getoutput("bluetoothctl info | grep 'Connected: yes'")
        self.mouse_status.setText(f"HP 240 MOUSE: {'CONNECTED' if 'yes' in bt else 'DISCONNECTED'}")
        if 'yes' in bt: self.mouse_status.setStyleSheet("color: #00FFCC; font-size: 14px;")
        else: self.mouse_status.setStyleSheet("color: #FF3333; font-size: 14px;")

        active = subprocess.call(["cmd.exe", "/c", "exit"] if __import__("os").name == "nt" else ["tmux", "has-session", "-t", "cloud-move"], stderr=subprocess.DEVNULL)
        self.cloud_status.setText(f"RCLONE JOB: {'RUNNING [TMUX]' if active == 0 else 'IDLE'}")
        if active == 0: self.cloud_status.setStyleSheet("color: #00FFCC; font-size: 14px;")
        else: self.cloud_status.setStyleSheet("color: #666; font-size: 14px;")

    def update_metric(self, widget_dict, percent, text=None):
        widget_dict["bar"].setValue(int(percent))
        if text:
            widget_dict["label"].setText(text)
        else:
            widget_dict["label"].setText(f"{percent}%")

if __name__ == '__main__':
    app = QApplication(sys.argv)
    ex = SingularityNOC()
    ex.show()
    sys.exit(app.exec())
