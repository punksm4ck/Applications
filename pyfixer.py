import tkinter as tk
from tkinter import scrolledtext, messagebox
import ast
class PyFixer:
    def __init__(self, root):
        self.root = root
        self.root.title("PyFixer - Python Code Analyzer")
        self.root.geometry("600x500")
        self.text_area = scrolledtext.ScrolledText(root, wrap=tk.WORD, font=("Courier", 12))
        self.text_area.pack(expand=True, fill=tk.BOTH, padx=10, pady=10)
        self.analyze_btn = tk.Button(root, text="Analyze Code", command=self.analyze, font=("Arial", 14))
        self.analyze_btn.pack(pady=10)
    def analyze(self):
        code = self.text_area.get("1.0", tk.END)
        try:
            ast.parse(code)
            messagebox.showinfo("Result", "Syntax is valid. No structural errors detected.")
        except SyntaxError as e:
            messagebox.showerror("Syntax Error", f"Error on line {e.lineno}: {e.msg}")
if __name__ == "__main__":
    root = tk.Tk()
    app = PyFixer(root)
    root.mainloop()
