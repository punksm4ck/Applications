import sys, os, time, re
from datetime import datetime
from PyQt6.QtWidgets import (QApplication, QWidget, QVBoxLayout, QGridLayout, 
                             QLabel, QProgressBar, QPushButton, QSizePolicy, QHBoxLayout)
from PyQt6.QtCore import QTimer, Qt
from PyQt6.QtGui import QFont

SEARCH_DIR = "C:/Users/tsann/Scripts/Singularity/"
SESSION_TARGET_HOURS = 24 # Upped to 24-hour marathon [cite: 2026-02-25]

class ScrapeMonitorGUI(QWidget):
    def __init__(self):
        super().__init__()
        self.last_size = 0
        self.is_pinned = False
        self.initUI()
        self.update_metrics()
        
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_metrics)
        self.timer.start(1000)

    def initUI(self):
        self.setWindowTitle('TITAN SCRAPE MONITOR v3.2 [24H MODE]')
        self.setMinimumSize(550, 480)
        self.setStyleSheet("QWidget { background-color: #050505; color: #00FFCC; font-family: 'Consolas'; }")
        
        layout = QVBoxLayout()
        
        header_row = QHBoxLayout()
        self.header = QLabel("NODE: SINGULARITY 24H MARATHON")
        self.header.setStyleSheet("font-weight: bold; color: #00FFCC;")
        
        self.pin_btn = QPushButton("PIN")
        self.pin_btn.setFixedWidth(60)
        self.pin_btn.setCheckable(True)
        self.pin_btn.clicked.connect(self.toggle_pin)
        self.pin_btn.setStyleSheet("QPushButton { background: #1a1a1a; color: #888; border: 1px solid #333; } "
                                 "QPushButton:checked { background: #00FFCC; color: #050505; }")
        
        header_row.addWidget(self.header)
        header_row.addWidget(self.pin_btn)
        layout.addLayout(header_row)

        self.file_lbl = QLabel("Detecting New Flux...")
        self.file_lbl.setWordWrap(True)
        self.file_lbl.setStyleSheet("color: #888888; border-top: 1px solid #1a1a1a; padding-top: 5px;")
        layout.addWidget(self.file_lbl)

        self.prog_bar = QProgressBar()
        self.prog_bar.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.prog_bar.setStyleSheet("""
            QProgressBar { border: 2px solid #1a1a1a; border-radius: 5px; text-align: center; height: 40px; background: #0a0a0a; font-weight: bold; }
            QProgressBar::chunk { background-color: #00FFCC; }
        """)
        layout.addWidget(self.prog_bar)

        self.metrics_grid = QGridLayout()
        self.metric_widgets = {}
        metrics = [
            ("ELAPSED TIME", 0, 0), ("TIME REMAINING", 0, 1),
            ("DATA ACCUMULATED", 1, 0), ("EST. REMAINING DATA", 1, 1),
            ("LIVE BITRATE", 2, 0), ("24H AVG BITRATE", 2, 1)
        ]

        for label, row, col in metrics:
            self.metric_widgets[label] = self.create_metric(self.metrics_grid, label, row, col)
            
        layout.addLayout(self.metrics_grid)

        self.storage_lbl = QLabel("STORAGE: Checking SSD Health...")
        self.storage_lbl.setStyleSheet("color: #FFCC00; border-top: 1px solid #1a1a1a; padding: 10px;")
        layout.addWidget(self.storage_lbl)
        
        self.setLayout(layout)

    def create_metric(self, layout, label, row, col):
        box = QVBoxLayout()
        lbl = QLabel(label)
        val = QLabel("---")
        val.setStyleSheet("font-weight: bold; color: #00FFCC;")
        box.addWidget(lbl)
        box.addWidget(val)
        layout.addLayout(box, row, col)
        return {"label": lbl, "value": val}

    def toggle_pin(self):
        self.is_pinned = not self.is_pinned
        if self.is_pinned:
            self.setWindowFlags(self.windowFlags() | Qt.WindowType.WindowStaysOnTopHint)
        else:
            self.setWindowFlags(self.windowFlags() & ~Qt.WindowType.WindowStaysOnTopHint)
        self.show()

    def resizeEvent(self, event):
        w = self.width()
        h_size = max(14, w // 30)
        l_size = max(8, w // 65)
        v_size = max(16, w // 28)
        self.header.setStyleSheet(f"font-size: {h_size}px; font-weight: bold;")
        for m in self.metric_widgets.values():
            m["label"].setStyleSheet(f"font-size: {l_size}px; color: #008888; font-weight: bold;")
            m["value"].setStyleSheet(f"font-size: {v_size}px; font-weight: bold; color: #00FFCC;")
        super().resizeEvent(event)

    def get_flux_stats(self):
        try:
            files = [f for f in os.listdir(SEARCH_DIR) if f.endswith('.ts.part')]
            if not files: return None, 0, 0
            active_file = max([os.path.join(SEARCH_DIR, f) for f in files], key=os.path.getmtime)
            # Pulling new start timestamp from filename chronology [cite: 2026-02-25]
            fname = os.path.basename(active_file)
            match = re.search(r"(\d{4}-\d{2}-\d{2} \d{2}_\d{2})", fname)
            start_ts = datetime.strptime(match.group(1), "%Y-%m-%d %H_%M").timestamp() if match else os.stat(active_file).st_ctime
            return active_file, os.stat(active_file).st_size, start_ts
        except: return None, 0, 0

    def update_metrics(self):
        path, current_size, start_ts = self.get_flux_stats()
        if not path: return
        now = time.time()
        elapsed = now - start_ts
        target_secs = SESSION_TARGET_HOURS * 3600
        remaining = target_secs - elapsed
        pct = (elapsed / target_secs) * 100
        live_rate = (current_size - self.last_size) / (1024 * 1024) if self.last_size > 0 else 0
        avg_rate_mb = (current_size / (1024 * 1024)) / elapsed if elapsed > 0 else 0
        est_rem_gb = (avg_rate_mb * max(0, remaining)) / 1024
        self.last_size = current_size
        
        self.file_lbl.setText(f"FILE: {os.path.basename(path)}")
        self.prog_bar.setValue(int(min(max(pct, 0), 100)))
        self.metric_widgets["ELAPSED TIME"]["value"].setText(self.format_time(elapsed))
        self.metric_widgets["TIME REMAINING"]["value"].setText(self.format_time(remaining))
        self.metric_widgets["DATA ACCUMULATED"]["value"].setText(f"{current_size/(1024**3):.3f} GB")
        self.metric_widgets["EST. REMAINING DATA"]["value"].setText(f"{max(0, est_rem_gb):.2f} GB")
        self.metric_widgets["LIVE BITRATE"]["value"].setText(f"{live_rate:.2f} MB/s")
        self.metric_widgets["24H AVG BITRATE"]["value"].setText(f"{avg_rate_mb:.2f} MB/s")
        
        st = os.statvfs('/')
        free_gb = (st.f_bavail * st.f_frsize) / (1024**3)
        self.storage_lbl.setText(f"OSIRIS SSD: {free_gb:.2f} GB FREE | TARGET: ~{est_rem_gb:.2f} GB")
        if free_gb < (est_rem_gb + 5):
            self.storage_lbl.setStyleSheet("color: #FF3333; font-weight: bold;")

    def format_time(self, seconds):
        if seconds < 0: return "00:00:00"
        hrs, rem = divmod(int(seconds), 3600)
        mins, secs = divmod(rem, 60)
        return f"{hrs:02d}:{mins:02d}:{secs:02d}"

if __name__ == '__main__':
    app = QApplication(sys.argv)
    gui = ScrapeMonitorGUI()
    gui.show()
    sys.exit(app.exec())

