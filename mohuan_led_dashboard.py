import tkinter as tk
from tkinter import colorchooser
class LEDDashboard:
    def __init__(self, root):
        self.root = root
        self.root.title("MohuanLED Dashboard")
        self.root.geometry("300x200")
        self.color_btn = tk.Button(root, text="Select Color", command=self.choose_color, bg="white", font=("Arial", 14))
        self.color_btn.pack(expand=True, fill=tk.BOTH, padx=20, pady=20)
        self.power_btn = tk.Button(root, text="Toggle Power", command=self.toggle_power, font=("Arial", 14))
        self.power_btn.pack(expand=True, fill=tk.BOTH, padx=20, pady=20)
    def choose_color(self):
        color_code = colorchooser.askcolor(title="Choose LED Color")
        if color_code[1]:
            self.color_btn.config(bg=color_code[1])
            print(f"Sending color {color_code[1]} to MohuanLED...")
    def toggle_power(self):
        print("Toggling MohuanLED power...")
if __name__ == "__main__":
    root = tk.Tk()
    app = LEDDashboard(root)
    root.mainloop()
