import os
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext

from agent import run_code_agent

DEFAULT_BASE_URL = "https://api.deepseek.com"
DEFAULT_MODEL = "deepseek-v4-pro"
DEFAULT_TASK = "Generate desktop tkinter Space Fractions game with UI + Section L artifacts"


class CodeAgentGUI:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("SpaceFractionsAgent — Architecture to Code")
        self.root.geometry("760x620")

        pad_x, pad_y = 10, 6

        tk.Label(root, text="API Key:").grid(row=0, column=0, sticky="w", padx=pad_x, pady=pad_y)
        self.key_entry = tk.Entry(root, width=64, show="*")
        self.key_entry.grid(row=0, column=1, columnspan=2, sticky="w", padx=pad_x, pady=pad_y)

        tk.Label(root, text="Base URL:").grid(row=1, column=0, sticky="w", padx=pad_x, pady=pad_y)
        self.url_entry = tk.Entry(root, width=64)
        self.url_entry.insert(0, DEFAULT_BASE_URL)
        self.url_entry.grid(row=1, column=1, columnspan=2, sticky="w", padx=pad_x, pady=pad_y)

        tk.Label(root, text="Model ID:").grid(row=2, column=0, sticky="w", padx=pad_x, pady=pad_y)
        self.model_entry = tk.Entry(root, width=64)
        self.model_entry.insert(0, DEFAULT_MODEL)
        self.model_entry.grid(row=2, column=1, columnspan=2, sticky="w", padx=pad_x, pady=pad_y)

        tk.Label(root, text="Task Prompt:").grid(row=3, column=0, sticky="w", padx=pad_x, pady=pad_y)
        self.task_entry = tk.Entry(root, width=64)
        self.task_entry.insert(0, DEFAULT_TASK)
        self.task_entry.grid(row=3, column=1, columnspan=2, sticky="w", padx=pad_x, pady=pad_y)

        self.doc_var = tk.StringVar()
        tk.Label(root, text="Architecture_Documentation.md:").grid(row=4, column=0, sticky="w", padx=pad_x, pady=pad_y)
        tk.Entry(root, textvariable=self.doc_var, width=50).grid(row=4, column=1, sticky="w", padx=pad_x, pady=pad_y)
        tk.Button(root, text="Browse", command=lambda: self._pick_file(self.doc_var)).grid(row=4, column=2, padx=5)

        self.view_var = tk.StringVar()
        tk.Label(root, text="Architecture_View.md:").grid(row=5, column=0, sticky="w", padx=pad_x, pady=pad_y)
        tk.Entry(root, textvariable=self.view_var, width=50).grid(row=5, column=1, sticky="w", padx=pad_x, pady=pad_y)
        tk.Button(root, text="Browse", command=lambda: self._pick_file(self.view_var)).grid(row=5, column=2, padx=5)

        self.out_var = tk.StringVar()
        tk.Label(root, text="Output Directory:").grid(row=6, column=0, sticky="w", padx=pad_x, pady=pad_y)
        tk.Entry(root, textvariable=self.out_var, width=50).grid(row=6, column=1, sticky="w", padx=pad_x, pady=pad_y)
        tk.Button(root, text="Select", command=self._pick_dir).grid(row=6, column=2, padx=5)

        self.run_btn = tk.Button(
            root,
            text="Run Code Agent",
            command=self.on_run,
            bg="#1d4ed8",
            fg="white",
            font=("Segoe UI", 10, "bold"),
            padx=18,
            pady=6,
        )
        self.run_btn.grid(row=7, column=0, columnspan=3, pady=10)

        self.log_area = scrolledtext.ScrolledText(root, width=90, height=20, state="disabled", font=("Consolas", 9))
        self.log_area.grid(row=8, column=0, columnspan=3, padx=pad_x, pady=pad_y)

    def _pick_file(self, var: tk.StringVar):
        path = filedialog.askopenfilename(filetypes=[("Markdown", "*.md"), ("All files", "*.*")])
        if path:
            var.set(path)

    def _pick_dir(self):
        path = filedialog.askdirectory()
        if path:
            self.out_var.set(path)

    def log(self, text: str):
        self.root.after(0, self._append_log, text)

    def _append_log(self, text: str):
        self.log_area.config(state="normal")
        self.log_area.insert(tk.END, text + "\n")
        self.log_area.see(tk.END)
        self.log_area.config(state="disabled")

    def on_run(self):
        api_key = self.key_entry.get().strip() or os.environ.get("DEEPSEEK_API_KEY", "").strip()
        base_url = self.url_entry.get().strip()
        model_id = self.model_entry.get().strip()
        task_prompt = self.task_entry.get().strip()
        doc_path = self.doc_var.get().strip()
        view_path = self.view_var.get().strip()
        out_dir = self.out_var.get().strip()

        if not all([api_key, base_url, model_id, doc_path, view_path, out_dir]):
            messagebox.showerror("Missing Input", "Fill API Key, Base URL, Model ID, both .md files, and Output Directory.")
            return

        self.run_btn.config(state="disabled", text="Running...")
        threading.Thread(
            target=self._worker,
            args=(api_key, base_url, model_id, doc_path, view_path, out_dir, task_prompt),
            daemon=True,
        ).start()

    def _worker(self, api_key, base_url, model_id, doc_path, view_path, out_dir, task_prompt):
        try:
            run_code_agent(api_key, base_url, model_id, doc_path, view_path, out_dir, task_prompt, self.log)
            self.root.after(0, lambda: messagebox.showinfo("Done", "Code generation completed."))
        except Exception as exc:
            self.log(f"[ERROR]: {exc}")
            self.root.after(0, lambda err=str(exc): messagebox.showerror("Error", err))
        finally:
            self.root.after(0, lambda: self.run_btn.config(state="normal", text="Run Code Agent"))


if __name__ == "__main__":
    root = tk.Tk()
    CodeAgentGUI(root)
    root.mainloop()
