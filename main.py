import tkinter as tk
from tkinter import scrolledtext, messagebox, filedialog, ttk
import pyperclip
import re
import threading
import time

class ClipboardAppV2:
    def __init__(self, root):
        self.root = root
        self.root.title("Clipboard Automator V1 - Before & After View")
        self.root.geometry("1000x800")

        # Styles
        style = ttk.Style()
        style.theme_use('clam')

        # Application State
        self.is_running = False
        self.last_clipboard_content = ""
        self.processed_content = ""

        # --- Top Control Bar ---
        control_frame = tk.Frame(root, bg="#f0f0f0", pady=10)
        control_frame.pack(fill=tk.X, side=tk.TOP)

        # Power Button
        self.toggle_btn = tk.Button(control_frame, text="🛑 STOPPED", bg="#ffcccc", fg="#cc0000",
                                  font=("Segoe UI", 12, "bold"), width=15, command=self.toggle_app)
        self.toggle_btn.pack(side=tk.LEFT, padx=20)

        # Status Label
        self.status_label = tk.Label(control_frame, text="Ready", bg="#f0f0f0", font=("Segoe UI", 10))
        self.status_label.pack(side=tk.LEFT, padx=10)

        # Regex Frame
        regex_frame = tk.LabelFrame(root, text="Step 1: Regex Filter (Only process matches)", padx=10, pady=5)
        regex_frame.pack(fill=tk.X, padx=10, pady=5, side=tk.TOP)

        self.regex_var = tk.StringVar(value=r".*")
        regex_entry = tk.Entry(regex_frame, textvariable=self.regex_var, font=("Consolas", 11), bg="#ffffdd")
        regex_entry.pack(fill=tk.X)
        tk.Label(regex_frame, text="Example: ^\d+$ (Only numbers) | .* (Everything)", fg="gray").pack(anchor="w")

        # --- Main Split View (Before vs After) ---
        # Using PanedWindow for resizable split view
        self.paned_window = ttk.PanedWindow(root, orient=tk.HORIZONTAL)
        self.paned_window.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Left Panel: Original Input
        frame_input = tk.LabelFrame(self.paned_window, text="ORIGINAL CLIPBOARD (Input)", font=("Segoe UI", 10, "bold"), fg="#0055aa")
        self.paned_window.add(frame_input, weight=1)

        self.input_text = scrolledtext.ScrolledText(frame_input, height=15, font=("Consolas", 10))
        self.input_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Right Panel: Final Result
        frame_output = tk.LabelFrame(self.paned_window, text="PROCESSED RESULT (Copied Back)", font=("Segoe UI", 10, "bold"), fg="#008800")
        self.paned_window.add(frame_output, weight=1)

        self.output_text = scrolledtext.ScrolledText(frame_output, height=15, font=("Consolas", 10), bg="#e6fffa")
        self.output_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # --- Bottom Panel: Script Editor ---
        frame_script = tk.LabelFrame(root, text="Step 2: Python Script Logic", padx=10, pady=5)
        frame_script.pack(fill=tk.BOTH, expand=True, padx=10, pady=10, side=tk.BOTTOM)

        # Script Toolbar
        toolbar = tk.Frame(frame_script)
        toolbar.pack(fill=tk.X)
        tk.Button(toolbar, text="📂 Load Script", command=self.load_script).pack(side=tk.LEFT)
        tk.Button(toolbar, text="▶ Test Run Now (Manual)", command=self.manual_run).pack(side=tk.LEFT, padx=10)
        tk.Label(toolbar, text="Variables: input_text -> output_text", fg="gray").pack(side=tk.RIGHT)

        self.script_text = scrolledtext.ScrolledText(frame_script, height=10, font=("Consolas", 10), bg="#f8f9fa")
        self.script_text.pack(fill=tk.BOTH, expand=True)

        default_script = """# Process 'input_text' and assign to 'output_text'
# Example: Add a prefix and convert to upper case

prefix = "PROCESSED: "
output_text = prefix + input_text.upper()
"""
        self.script_text.insert(tk.END, default_script)

        # Start loop
        self.check_clipboard()

    def toggle_app(self):
        self.is_running = not self.is_running
        if self.is_running:
            self.toggle_btn.config(text="⚡ RUNNING", bg="#ccffcc", fg="#006600")
            self.status_label.config(text="Monitoring clipboard for changes...", fg="green")
            # Update baseline so we don't trigger on stale content
            try:
                self.last_clipboard_content = pyperclip.paste()
            except:
                pass
        else:
            self.toggle_btn.config(text="🛑 STOPPED", bg="#ffcccc", fg="#cc0000")
            self.status_label.config(text="App is paused.", fg="black")

    def load_script(self):
        filename = filedialog.askopenfilename(filetypes=[("Python Files", "*.py"), ("Text Files", "*.txt")])
        if filename:
            try:
                with open(filename, 'r') as f:
                    self.script_text.delete(1.0, tk.END)
                    self.script_text.insert(tk.END, f.read())
            except Exception as e:
                messagebox.showerror("Error", str(e))

    def manual_run(self):
        """Allow user to test the script with current input box content without copying."""
        current_input = self.input_text.get(1.0, tk.END).strip()
        if not current_input:
            messagebox.showinfo("Info", "Input box is empty. Paste something there to test.")
            return
        self.process_text(current_input, update_clipboard=False)

    def check_clipboard(self):
        if self.is_running:
            try:
                current_text = pyperclip.paste()
                # If content changed AND it's not what we just wrote (prevent loops)
                if current_text != self.last_clipboard_content and current_text != self.processed_content:
                    self.last_clipboard_content = current_text
                    self.process_text(current_text, update_clipboard=True)
            except Exception as e:
                print(f"Clipboard Error: {e}")

        self.root.after(500, self.check_clipboard)

    def process_text(self, text, update_clipboard=True):
        # 1. Show Input
        self.input_text.delete(1.0, tk.END)
        self.input_text.insert(tk.END, text)

        # 2. Check Regex
        pattern = self.regex_var.get()
        try:
            if not re.search(pattern, text):
                self.status_label.config(text="Ignored: Text did not match Regex.", fg="orange")
                return
        except re.error as e:
            self.status_label.config(text=f"Regex Error: {e}", fg="red")
            return

        self.status_label.config(text="Processing...", fg="blue")

        # 3. Run Script
        script = self.script_text.get(1.0, tk.END)
        local_scope = {'input_text': text, 'output_text': None}

        try:
            exec(script, {}, local_scope)
            result = local_scope.get('output_text')

            if result is not None:
                result_str = str(result)

                # 4. Show Output
                self.output_text.delete(1.0, tk.END)
                self.output_text.insert(tk.END, result_str)

                # 5. Copy Back (if in auto mode)
                if update_clipboard:
                    self.processed_content = result_str
                    pyperclip.copy(result_str)
                    self.last_clipboard_content = result_str # Update baseline
                    self.status_label.config(text="Success! Result copied to clipboard.", fg="green")
                else:
                    self.status_label.config(text="Test Run Complete (Clipboard NOT updated)", fg="blue")
            else:
                self.status_label.config(text="Error: 'output_text' variable not set in script", fg="red")

        except Exception as e:
            self.output_text.delete(1.0, tk.END)
            self.output_text.insert(tk.END, f"Script Error:\n{e}")
            self.status_label.config(text="Script Error", fg="red")

if __name__ == "__main__":
    root = tk.Tk()
    app = ClipboardAppV2(root)
    root.mainloop()
