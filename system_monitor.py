import tkinter as tk
from tkinter import ttk
import psutil
class SystemMonitor:
    def __init__(self, root):
        self.root = root
        self.root.title("Comprehensive System Monitor")
        self.root.geometry("400x300")
        self.cpu_label = ttk.Label(root, text="CPU: 0%", font=("Arial", 16))
        self.cpu_label.pack(pady=10)
        self.mem_label = ttk.Label(root, text="Memory: 0%", font=("Arial", 16))
        self.mem_label.pack(pady=10)
        self.disk_label = ttk.Label(root, text="Disk: 0%", font=("Arial", 16))
        self.disk_label.pack(pady=10)
        self.update_stats()
    def update_stats(self):
        cpu = psutil.cpu_percent()
        mem = psutil.virtual_memory().percent
        disk = psutil.disk_usage('/').percent
        self.cpu_label.config(text=f"CPU: {cpu}%")
        self.mem_label.config(text=f"Memory: {mem}%")
        self.disk_label.config(text=f"Disk: {disk}%")
        self.root.after(1000, self.update_stats)
if __name__ == "__main__":
    root = tk.Tk()
    app = SystemMonitor(root)
    root.mainloop()
