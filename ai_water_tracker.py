import tkinter as tk
class WaterTracker:
    def __init__(self, root):
        self.root = root
        self.root.title("AI Water Tracker")
        self.root.geometry("300x250")
        self.total_ml = 0
        self.label = tk.Label(root, text="Daily Intake: 0 ml", font=("Arial", 16))
        self.label.pack(pady=20)
        self.btn_250 = tk.Button(root, text="+250 ml", command=lambda: self.add_water(250), font=("Arial", 14))
        self.btn_250.pack(pady=5)
        self.btn_500 = tk.Button(root, text="+500 ml", command=lambda: self.add_water(500), font=("Arial", 14))
        self.btn_500.pack(pady=5)
        self.btn_reset = tk.Button(root, text="Reset", command=self.reset_water, font=("Arial", 12), fg="red")
        self.btn_reset.pack(pady=20)
    def add_water(self, amount):
        self.total_ml += amount
        self.label.config(text=f"Daily Intake: {self.total_ml} ml")
    def reset_water(self):
        self.total_ml = 0
        self.label.config(text="Daily Intake: 0 ml")
if __name__ == "__main__":
    root = tk.Tk()
    app = WaterTracker(root)
    root.mainloop()
