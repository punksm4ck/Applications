import sys
import os
import datetime
import json
import subprocess
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                             QHBoxLayout, QPushButton, QLabel, QTableWidget,
                             QTableWidgetItem, QFrame, QHeaderView, QLineEdit,
                             QToolButton, QProgressBar)
from PyQt6.QtCore import Qt, QSize, QThread, pyqtSignal
from PyQt6.QtGui import QColor, QPixmap, QIcon

class CloudWorker(QThread):
    finished = pyqtSignal(dict)
    def run(self):
        stats = {}
        for remote in ["gdrive:", "dropbox:", "onedrive:"]:
            try:
                res = subprocess.check_output(["rclone", "about", remote, "--json"], timeout=5)
                stats[remote] = json.loads(res)
            except Exception:
                stats[remote] = {"total": 1, "used": 0}
        self.finished.emit(stats)

class SingularityDrive(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Singularity Drive - S_Drive")
        self.resize(1200, 800)

        self.locations = {
            "Home": os.path.expanduser("~"),
            "My Drive": "/home/tsann/WD_HDD",
            "Computers": "/home/tsann/NAS_S_Drive",
            "Shared with me": "/home/tsann/NAS_S_Drive/Shared",
            "Recent": "C:/Users/tsann/Scripts/Singularity",
            "Starred": "/home/tsann/WD_HDD/Favorites",
            "Trash": "/home/tsann/WD_HDD/$RECYCLE.BIN",
            "Storage": "/home/tsann/WD_HDD"
        }

        self.current_path = self.locations["My Drive"]
        self.init_ui()

        self.worker = CloudWorker()
        self.worker.finished.connect(self.update_clouds)
        self.worker.start()

    def init_ui(self):
        bg, side, text, accent, border, hover = "#1e1e1e", "#202124", "#e8eaed", "#8ab4f8", "#3c4043", "#35363a"
        self.setStyleSheet(f"""
            QMainWindow, QWidget {{ background-color: {bg}; color: {text}; font-family: 'Ubuntu', sans-serif; }}
            QFrame#Sidebar {{ background-color: {side}; border-right: 1px solid {border}; }}
            QLineEdit {{ background-color: {side}; border-radius: 24px; padding: 12px; border: 1px solid {border}; color: {text}; }}
            QPushButton {{ text-align: left; padding: 10px 20px; border-radius: 20px; border: none; background: transparent; color: {text}; }}
            QPushButton:hover {{ background-color: {hover}; }}
            QPushButton#NewBtn {{ background-color: {bg}; color: {accent}; border: 1px solid {border}; padding: 15px; border-radius: 25px; font-weight: bold; margin-bottom: 15px; }}
            QTableWidget {{ background-color: {bg}; gridline-color: transparent; border: none; color: {text}; }}
            QHeaderView::section {{ background-color: {bg}; padding: 10px; border: none; border-bottom: 1px solid {border}; font-weight: bold; color: {text}; }}
            QProgressBar {{ background-color: {border}; border: none; border-radius: 2px; height: 4px; }}
            QProgressBar::chunk {{ background-color: {accent}; }}
        """)

        main_layout = QHBoxLayout()
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(250)
        side_vbox = QVBoxLayout(sidebar)

        new_btn = QPushButton("  +  New")
        new_btn.setObjectName("NewBtn")
        side_vbox.addWidget(new_btn)

        for name, path in self.locations.items():
            btn = QPushButton(f"  {name}")
            btn.clicked.connect(lambda checked, p=path: self.update_view(p))
            side_vbox.addWidget(btn)

        side_vbox.addStretch()

        self.meters = {}
        for cloud in ["Google Drive", "Dropbox", "OneDrive"]:
            lbl = QLabel(f"{cloud}: Loading...")
            lbl.setStyleSheet("font-size: 10px; margin-left: 20px; opacity: 0.7;")
            bar = QProgressBar()
            bar.setTextVisible(False)
            bar.setStyleSheet("margin: 2px 20px 10px 20px;")
            side_vbox.addWidget(lbl)
            side_vbox.addWidget(bar)
            self.meters[cloud.split()[0].lower()] = (lbl, bar)

        main_layout.addWidget(sidebar)

        content = QWidget()
        cvbox = QVBoxLayout(content)
        nav = QHBoxLayout()

        self.back_btn = QToolButton()
        self.back_btn.setText(" < ")
        self.back_btn.clicked.connect(lambda: self.update_view(os.path.dirname(self.current_path)))

        self.search = QLineEdit()
        self.search.setPlaceholderText("Search in Drive")
        self.search.setReadOnly(True)

        nav.addWidget(self.back_btn)
        nav.addWidget(self.search)
        cvbox.addLayout(nav)

        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["Preview", "Name", "Last Modified"])
        self.table.setIconSize(QSize(64, 64))
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.setShowGrid(False)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.itemDoubleClicked.connect(self.on_double_click)
        cvbox.addWidget(self.table)

        main_layout.addWidget(content)

        central = QWidget()
        central.setLayout(main_layout)
        self.setCentralWidget(central)

        self.update_view(self.current_path)

    def get_thumb(self, path):
        if os.path.isdir(path):
            try:
                for f in os.listdir(path):
                    if f.lower().endswith(('.jpg', '.png', '.jpeg')):
                        return os.path.join(path, f)
            except: pass
        elif path.lower().endswith(('.jpg', '.png', '.jpeg')):
            return path
        return None

    def update_view(self, path):
        if not os.path.exists(path):
            try:
                os.makedirs(path, exist_ok=True)
            except Exception as e:
                self.table.setRowCount(0)
                self.add_row(None, f"Directory Unreachable: {e}", "--", False)
                return

        self.current_path = path
        self.search.setText(path)
        self.table.setRowCount(0)

        self.add_row(None, "..", "--", is_dir=True)

        try:
            for entry in os.scandir(path):
                if entry.name.startswith('.'): continue
                mtime = datetime.datetime.fromtimestamp(entry.stat().st_mtime).strftime('%Y-%m-%d %H:%M')
                self.add_row(entry.path, entry.name, mtime, entry.is_dir())
        except Exception as e:
            print(f"Error reading directory {path}: {e}")

    def add_row(self, path, name, date, is_dir):
        row = self.table.rowCount()
        self.table.insertRow(row)

        preview = QTableWidgetItem()
        if path and name != "..":
            thumb = self.get_thumb(path)
            if thumb:
                pix = QPixmap(thumb).scaled(64, 64, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
                preview.setIcon(QIcon(pix))
            else:
                preview.setText("📁" if is_dir else "📄")
        else:
            preview.setText("📁")

        self.table.setItem(row, 0, preview)
        self.table.setItem(row, 1, QTableWidgetItem(name))
        self.table.setItem(row, 2, QTableWidgetItem(date))
        self.table.setRowHeight(row, 70)

    def update_clouds(self, stats):
        mapping = {"gdrive:": "google", "dropbox:": "dropbox", "onedrive:": "onedrive"}
        for remote, key in mapping.items():
            if remote in stats and key in self.meters:
                total = stats[remote].get("total", 1)
                used = stats[remote].get("used", 0)
                lbl, bar = self.meters[key]
                lbl.setText(f"{key.capitalize()}: {used/(1024**3):.1f}GB of {total/(1024**3):.0f}GB")
                bar.setValue(int((used / total) * 100))

    def on_double_click(self, item):
        if item.column() == 1:
            name = item.text()
            if name == "..":
                self.update_view(os.path.dirname(self.current_path))
            else:
                new_path = os.path.join(self.current_path, name)
                if os.path.isdir(new_path):
                    self.update_view(new_path)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = SingularityDrive()
    window.show()
    sys.exit(app.exec())

