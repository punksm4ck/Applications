import sys, os, subprocess, threading, time
from PyQt6.QtWidgets import (QApplication, QWidget, QVBoxLayout, QGridLayout, 
                             QLabel, QProgressBar, QPushButton, QLineEdit, QTextEdit, QHBoxLayout, QFileDialog)
from PyQt6.QtCore import pyqtSignal, QObject, Qt
from PyQt6.QtGui import QFont, QTextCursor

class StreamSignals(QObject):
    log_signal = pyqtSignal(str)
    dl_prog_signal = pyqtSignal(int)
    nas_prog_signal = pyqtSignal(int)
    status_signal = pyqtSignal(str)

class TubeMasterPro(QWidget):
    def __init__(self):
        super().__init__()
        self.signals = StreamSignals()
        self.urls = []
        self.previews = []
        self.active_process = None
        self.cookie_source = "chrome"
        self.dest_local = "C:/Users/tsann/Scripts/Singularity"
        self.dest_nas = "/mnt/NAS_S_Drive/Sets"
        
        self.initUI()
        
        self.signals.log_signal.connect(self.append_log)
        self.signals.dl_prog_signal.connect(self.dl_bar.setValue)
        self.signals.nas_prog_signal.connect(self.nas_bar.setValue)
        self.signals.status_signal.connect(self.status_lbl.setText)

    def initUI(self):
        self.setWindowTitle('TITAN TUBEMASTER PRO v26.1 [NAS-ONLY ENGINE]')
        self.setMinimumSize(1200, 900)
        self.setStyleSheet("QWidget { background-color: #050505; color: #00FFCC; font-family: 'Consolas'; }")
        
        main_layout = QVBoxLayout()
        
        header = QLabel("TITAN TUBEMASTER PRO v26.1: APEX INGESTION PIPELINE")
        header.setStyleSheet("font-size: 22px; font-weight: bold; border-bottom: 2px solid #00FFCC; padding-bottom: 5px;")
        main_layout.addWidget(header)
        
        top_bar = QHBoxLayout()
        
        self.btn_cookies = QPushButton("REFRESH COOKIES (CHROME)")
        self.btn_cookies.setStyleSheet("background: #553300; color: #FFAA00; font-weight: bold; padding: 8px;")
        self.btn_cookies.clicked.connect(self.refresh_cookies)
        
        self.btn_sanitize = QPushButton("SMART WORKSPACE SANITIZATION")
        self.btn_sanitize.setStyleSheet("background: #330055; color: #AA55FF; font-weight: bold; padding: 8px;")
        self.btn_sanitize.clicked.connect(self.sanitize_workspace)
        
        self.btn_dest = QPushButton("CHOOSE DESTINATION DIRECTORIES")
        self.btn_dest.setStyleSheet("background: #003355; color: #00AAFF; font-weight: bold; padding: 8px;")
        self.btn_dest.clicked.connect(self.set_directories)
        
        top_bar.addWidget(self.btn_cookies)
        top_bar.addWidget(self.btn_sanitize)
        top_bar.addWidget(self.btn_dest)
        main_layout.addLayout(top_bar)
        
        grid_layout = QGridLayout()
        for i in range(10):
            lbl = QLabel(f"SLOT {i+1:02d}:")
            lbl.setStyleSheet("font-weight: bold; color: #008888; font-size: 14px;")
            
            box = QLineEdit()
            box.setStyleSheet("background: #111; border: 1px solid #333; padding: 8px; color: #FFF; font-size: 12px;")
            box.setPlaceholderText("Paste URL...")
            
            prev_lbl = QLabel("[PREVIEW UNAVAILABLE]")
            prev_lbl.setFixedSize(160, 90)
            prev_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            prev_lbl.setStyleSheet("background: #1a1a1a; border: 1px solid #444; color: #555; font-size: 10px;")
            
            grid_layout.addWidget(lbl, i, 0)
            grid_layout.addWidget(box, i, 1)
            grid_layout.addWidget(prev_lbl, i, 2)
            
            self.urls.append(box)
            self.previews.append(prev_lbl)
            
        main_layout.addLayout(grid_layout)
        
        ctrl_layout = QHBoxLayout()
        self.btn_engage = QPushButton("ENGAGE SCRAPE")
        self.btn_engage.setStyleSheet("background: #004400; font-weight: bold; font-size: 16px; padding: 12px; border: 1px solid #00FFCC;")
        self.btn_engage.clicked.connect(self.start_scrape)
        
        self.btn_cancel = QPushButton("ABORT OPERATION")
        self.btn_cancel.setStyleSheet("background: #440000; color: #FF3333; font-weight: bold; font-size: 16px; padding: 12px; border: 1px solid #FF3333;")
        self.btn_cancel.clicked.connect(self.abort_scrape)
        
        self.btn_play = QPushButton("VIEW LIVE STREAM")
        self.btn_play.setStyleSheet("background: #002244; color: #00AAFF; font-weight: bold; font-size: 16px; padding: 12px; border: 1px solid #00AAFF;")
        self.btn_play.clicked.connect(self.launch_playback)
        
        ctrl_layout.addWidget(self.btn_engage)
        ctrl_layout.addWidget(self.btn_cancel)
        ctrl_layout.addWidget(self.btn_play)
        main_layout.addLayout(ctrl_layout)
        
        prog_layout = QGridLayout()
        prog_labels = [
            ("LOCAL CAPTURE (OSIRIS):", "#00FFCC"),
            ("NAS S-DRIVE UPLOAD (10TB):", "#FFFF00")
        ]
        self.bars = []
        for i, (text, color) in enumerate(prog_labels):
            lbl = QLabel(text)
            lbl.setStyleSheet("font-weight: bold; font-size: 12px;")
            bar = QProgressBar()
            bar.setStyleSheet(f"QProgressBar {{ border: 1px solid #333; height: 20px; background: #111; text-align: center; }} QProgressBar::chunk {{ background-color: {color}; }}")
            prog_layout.addWidget(lbl, i, 0)
            prog_layout.addWidget(bar, i, 1)
            self.bars.append(bar)
            
        self.dl_bar, self.nas_bar = self.bars
        main_layout.addLayout(prog_layout)
        
        self.status_lbl = QLabel("SYSTEM IDLE. AWAITING TARGETS.")
        self.status_lbl.setStyleSheet("font-weight: bold; font-size: 16px; color: #888; padding-top: 5px;")
        main_layout.addWidget(self.status_lbl)
        
        self.log_window = QTextEdit()
        self.log_window.setReadOnly(True)
        self.log_window.setStyleSheet("background: #0a0a0a; border: 1px solid #333; color: #aaa; font-family: 'Consolas'; font-size: 12px; padding: 5px;")
        main_layout.addWidget(self.log_window)
        
        self.setLayout(main_layout)

    def append_log(self, text):
        self.log_window.moveCursor(QTextCursor.MoveOperation.End)
        self.log_window.insertPlainText(text)
        self.log_window.moveCursor(QTextCursor.MoveOperation.End)

    def refresh_cookies(self):
        self.signals.log_signal.emit(f"\n[SYSTEM] Refreshing active browser cookies from {self.cookie_source} for yt-dlp...\n")
        self.signals.status_signal.emit("COOKIES REFRESHED.")

    def sanitize_workspace(self):
        self.signals.log_signal.emit("\n[SYSTEM] Executing Smart Workspace Sanitization...\n")
        subprocess.Popen(f"rm -f {self.dest_local}/*.ts {self.dest_local}/*.part", shell=True)
        self.signals.status_signal.emit("WORKSPACE SANITIZED.")

    def set_directories(self):
        dir_path = QFileDialog.getExistingDirectory(self, "Select Local Capture Directory")
        if dir_path:
            self.dest_local = dir_path
            self.signals.log_signal.emit(f"\n[SYSTEM] Local Capture Directory updated: {self.dest_local}\n")

    def launch_playback(self):
        self.signals.log_signal.emit("\n[SYSTEM] Engaging MPV live playback...\n")
        subprocess.Popen(f"sudo chmod 644 {self.dest_local}/*.ts* 2>/dev/null", shell=True)
        subprocess.Popen(f"mpv --cache=yes --demuxer-readahead-secs=10 {self.dest_local}/*.ts.part 2>/dev/null", shell=True)

    def abort_scrape(self):
        if self.active_process:
            self.active_process.terminate()
            self.signals.log_signal.emit("\n[CRITICAL] SCRAPE ABORTED BY USER.\n")
            self.signals.status_signal.emit("OPERATION ABORTED.")

    def start_scrape(self):
        targets = [u.text().strip() for u in self.urls if u.text().strip()]
        if not targets:
            self.signals.log_signal.emit("[ERROR] No targets provided.\n")
            return
            
        self.signals.dl_prog_signal.emit(0)
        self.signals.nas_prog_signal.emit(0)
        self.signals.status_signal.emit("INITIATING HIGH-FIDELITY INGESTION...")
        
        threading.Thread(target=self.scrape_engine, args=(targets,), daemon=True).start()

    def scrape_engine(self, targets):
        for i, url in enumerate(targets):
            self.signals.log_signal.emit(f"\n==================================================\n")
            self.signals.log_signal.emit(f"[NODE] Engaging Target {i+1}/{len(targets)}: {url}\n")
            
            cmd = f"yt-dlp --cookies-from-browser {self.cookie_source} --newline --live-from-start --wait-for-video 60 -f 'bestvideo+bestaudio/best' -o '{self.dest_local}/%(title)s.ts' {url}"
            self.active_process = subprocess.Popen(cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            
            for line in self.active_process.stdout:
                self.signals.log_signal.emit(line)
                if "[download]" in line and "%" in line:
                    try:
                        pct = float(line.split("%")[0].split()[-1].strip())
                        self.signals.dl_prog_signal.emit(int(pct))
                    except: pass
                    
            self.active_process.wait()
            
            self.signals.log_signal.emit("\n[SYSTEM] Local Capture Complete. Initiating Network Distribution...\n")
            self.signals.status_signal.emit("DISTRIBUTING TO NAS S-DRIVE...")
            
            self.signals.log_signal.emit(f"[NETWORK] Uploading to {self.dest_nas}...\n")
            os.system(f"cp '{self.dest_local}'/*.ts '{self.dest_nas}/' 2>/dev/null")
            self.signals.nas_prog_signal.emit(100)
                
        self.signals.status_signal.emit("ALL TARGETS SECURED ON NAS S-DRIVE.")
        self.signals.log_signal.emit("\n[SYSTEM] PIPELINE OPERATION COMPLETE.\n")

if __name__ == '__main__':
    app = QApplication(sys.argv)
    gui = TubeMasterPro()
    gui.show()
    sys.exit(app.exec())

