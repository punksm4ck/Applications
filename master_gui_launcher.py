import sys
#!/usr/bin/env python3
import tkinter as tk
import subprocess
import os

class MasterLauncher:
    def __init__(self, root):
        self.root = root
        self.root.title("OSIRIS Master GUI Launcher")
        self.root.geometry("450x780")
        
        # Enterprise Asset Configuration
        self.script_path = os.path.abspath(__file__)
        self.desktop_file = os.path.expanduser("~/Desktop/master_gui_launcher.desktop")
        self.icon_path = "/home/tsann/Pictures/Icons/guimaster.png"
        
        # Inject window icon for taskbar/titlebar consistency
        if os.path.exists(self.icon_path):
            try:
                self.icon_img = tk.PhotoImage(file=self.icon_path)
                self.root.iconphoto(False, self.icon_img)
            except Exception as e:
                print(f"Icon Load Error: {e}")

        self.apps = [
            ("CSS Server Browser", "C:/Users/tsann/Scripts/css_server_browser.py"),
            ("CSS Server Browser V2", "C:/Users/tsann/Scripts/css_server_browser2.py"),
            ("Storage GUI", "C:/Users/tsann/Scripts/storage_gui.py"),
            ("TubeMaster Pro", "C:/Users/tsann/Scripts/tubemaster_pro.py"),
            ("NAS Drive GUI", "C:/Users/tsann/Scripts/GDrive_clone_GUI/NASDriveGUI.py"),
            ("Scrape GUI", "C:/Users/tsann/Scripts/scrape_gui.py"),
            ("Network GUI", "C:/Users/tsann/Scripts/network_gui.py"),
            ("Osiris RGB Controller", "C:/Users/tsann/Scripts/RGB/Osiris_RGB_Latest/gui/controller.py"),
            ("Ubuntu Process Monitor", "C:/Users/tsann/Scripts/ubuntu_process_monitor.py"),
            ("System Monitor", "C:/Users/tsann/Scripts/system_monitor.py"),
            ("MohuanLED Dashboard", "C:/Users/tsann/Scripts/mohuan_led_dashboard.py"),
            ("AI Water Tracker", "C:/Users/tsann/Scripts/ai_water_tracker.py"),
            ("PyFixer", "C:/Users/tsann/Scripts/pyfixer.py")
        ]
        
        self.build_ui()

    def build_ui(self):
        title_label = tk.Label(self.root, text="OSIRIS App Hub", font=("Arial", 16, "bold"))
        title_label.pack(pady=10)

        for name, path in self.apps:
            btn = tk.Button(self.root, text=name, font=("Arial", 11), width=35, pady=4,
                            command=lambda p=path: self.launch(p))
            btn.pack(pady=3)

        self.shortcut_btn = tk.Button(self.root, text="", font=("Arial", 10, "italic"), 
                                      width=35, pady=6, command=self.toggle_shortcut)
        self.shortcut_btn.pack(pady=20)
        self.update_shortcut_button_text()

        quit_btn = tk.Button(self.root, text="Quit Launcher", font=("Arial", 11, "bold"), 
                             width=35, pady=6, fg="red", command=self.root.destroy)
        quit_btn.pack(pady=10)

    def update_shortcut_button_text(self):
        if os.path.exists(self.desktop_file):
            self.shortcut_btn.config(text="Remove Desktop Shortcut", fg="orange")
        else:
            self.shortcut_btn.config(text="Create Desktop Shortcut", fg="green")

    def toggle_shortcut(self):
        if os.path.exists(self.desktop_file):
            os.remove(self.desktop_file)
        else:
            content = f"""[Desktop Entry]
Version=1.0
Type=Application
Name=OSIRIS Launcher
Exec=python3 {self.script_path}
Icon={self.icon_path}
Terminal=false
Categories=Utility;
"""
            with open(self.desktop_file, "w") as f:
                f.write(content)
            os.chmod(self.desktop_file, 0o755)
        
        self.update_shortcut_button_text()
        subprocess.run(["kbuildsycoca5", "--noincremental"], capture_output=True)

    def launch(self, path):
        if os.path.exists(path):
            subprocess.Popen([sys.executable, path])
        else:
            print(f"Execution Error: Target missing at {path}")

if __name__ == "__main__":
    root = tk.Tk()
    app = MasterLauncher(root)
    root.mainloop()

