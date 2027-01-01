import tkinter as tk
from tkinter import messagebox, simpledialog
from pathlib import Path

from game_logic import GameSession, QuestionBank


class SpaceFractionsApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Space Fractions — Desktop Edition")
        self.root.geometry("620x420")

        self.bank = QuestionBank(Path(__file__).with_name("questions.json"))
        self.session = GameSession(self.bank.questions)

        self.status_var = tk.StringVar(value="State: Playing | Score: 0")
        tk.Label(root, textvariable=self.status_var, font=("Segoe UI", 11, "bold")).pack(pady=8)

        ctrl = tk.Frame(root)
        ctrl.pack(pady=4)
        tk.Button(ctrl, text="Restart", command=self.restart).pack(side="left", padx=4)
        tk.Button(ctrl, text="Pause/Resume", command=self.toggle_pause).pack(side="left", padx=4)
        tk.Button(ctrl, text="Help", command=self.show_help).pack(side="left", padx=4)
        tk.Button(ctrl, text="Admin: Add Question", command=self.add_question).pack(side="left", padx=4)

        self.prompt_lbl = tk.Label(root, text="", font=("Segoe UI", 13), wraplength=560)
        self.prompt_lbl.pack(pady=18)

        self.btns_frame = tk.Frame(root)
        self.btns_frame.pack()
        self.option_buttons = []
        for _ in range(4):
            btn = tk.Button(self.btns_frame, text="", width=20, font=("Segoe UI", 11))
            btn.pack(pady=4)
            self.option_buttons.append(btn)

        self.feedback_lbl = tk.Label(root, text="", font=("Segoe UI", 10))
        self.feedback_lbl.pack(pady=12)

        self.render()

    def render(self):
        self.status_var.set(f"State: {self.session.state} | Score: {self.session.score}")
        q = self.session.current_question()
        if self.session.state == "GameOver" or not q:
            self.prompt_lbl.config(text=f"Mission Complete! Final Score: {self.session.score}")
            for b in self.option_buttons:
                b.pack_forget()
            return

        self.prompt_lbl.config(text=f"Q{self.session.index + 1}: {q['prompt']}")
        for idx, b in enumerate(self.option_buttons):
            if idx < len(q["options"]):
                opt = q["options"][idx]
                b.config(text=opt, state="normal" if self.session.state == "Playing" else "disabled",
                         command=lambda o=opt: self.answer(o))
                b.pack(pady=4)
            else:
                b.pack_forget()

    def answer(self, choice: str):
        ok = self.session.submit_answer(choice)
        self.feedback_lbl.config(text="Correct! +10" if ok else "Not quite — keep going!")
        self.render()

    def toggle_pause(self):
        if self.session.state == "Playing":
            self.session.pause()
        elif self.session.state == "Paused":
            self.session.resume()
        self.render()

    def restart(self):
        self.bank.load()
        self.session = GameSession(self.bank.questions)
        self.feedback_lbl.config(text="")
        for b in self.option_buttons:
            b.pack(pady=4)
        self.render()

    def show_help(self):
        messagebox.showinfo("Help", "Select the right fraction answer to earn 10 points. Use Pause/Resume anytime or add questions as Admin.")

    def add_question(self):
        prompt = simpledialog.askstring("Admin", "Enter fraction question:")
        if not prompt:
            return
        raw_opts = simpledialog.askstring("Admin", "Enter 4 options (comma-separated):")
        ans = simpledialog.askstring("Admin", "Enter exact correct option:")
        if raw_opts and ans:
            opts = [o.strip() for o in raw_opts.split(",") if o.strip()]
            self.bank.add_question(prompt.strip(), opts, ans.strip())
            messagebox.showinfo("Saved", "Question added. Click Restart to play it.")


if __name__ == "__main__":
    root = tk.Tk()
    SpaceFractionsApp(root)
    root.mainloop()
