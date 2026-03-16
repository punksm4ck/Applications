import tkinter as tk
from tkinter import ttk
import psutil
class ProcessMonitor:
    def __init__(self, root):
        self.root = root
        self.root.title("Ubuntu Process Monitor")
        self.root.geometry("800x600")
        self.tree = ttk.Treeview(root, columns=("PID", "Name", "CPU", "Memory"), show="headings")
        self.tree.heading("PID", text="PID")
        self.tree.heading("Name", text="Name")
        self.tree.heading("CPU", text="CPU")
        self.tree.heading("Memory", text="Memory")
        self.tree.pack(fill=tk.BOTH, expand=True)
        self.update_processes()
    def update_processes(self):
        for i in self.tree.get_children():
            self.tree.delete(i)
        for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_info']):
            try:
                mem_mb = proc.info['memory_info'].rss / (1024 * 1024)
                self.tree.insert("", "end", values=(proc.info['pid'], proc.info['name'], proc.info['cpu_percent'], f"{mem_mb:.2f} MB"))
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        self.root.after(2000, self.update_processes)
if __name__ == "__main__":
    root = tk.Tk()
    app = ProcessMonitor(root)
    root.mainloop()
