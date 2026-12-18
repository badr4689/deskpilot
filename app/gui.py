"""DeskPilot GUI — type a task in Darija/English/French, watch it work.

Safety defaults: dry-run ON (plan only, no clicks), approval per batch ON.
The API key is stored only in a local config file on the user's PC.
"""
import json
import threading
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

import core
from brain import Brain

CONFIG = Path.home() / ".deskpilot.json"
SHOT = Path(__file__).parent / "screen.jpg"


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("DeskPilot")
        self.geometry("900x640")
        self.stop_flag = threading.Event()
        cfg = {}
        if CONFIG.exists():
            cfg = json.loads(CONFIG.read_text(encoding="utf-8"))

        top = ttk.Frame(self, padding=10)
        top.pack(fill="x")
        ttk.Label(top, text="Task / شنو بغيتي ندير؟").pack(anchor="w")
        self.task = ttk.Entry(top, font=("Segoe UI", 13))
        self.task.pack(fill="x", pady=4)

        row = ttk.Frame(top)
        row.pack(fill="x", pady=4)
        self.dry = tk.BooleanVar(value=True)
        self.approve = tk.BooleanVar(value=True)
        ttk.Checkbutton(row, text="Dry-run (plan only)", variable=self.dry).pack(side="left")
        ttk.Checkbutton(row, text="Approve each batch", variable=self.approve).pack(side="left", padx=12)
        self.start_btn = ttk.Button(row, text="▶ Start", command=self.start)
        self.start_btn.pack(side="right")
        ttk.Button(row, text="■ Stop", command=self.stop_flag.set).pack(side="right", padx=6)

        settings = ttk.LabelFrame(self, text="AI model (your own API key, stays on this PC)", padding=10)
        settings.pack(fill="x", padx=10)
        self.base_url = self._field(settings, "Base URL", cfg.get("base_url", "https://openrouter.ai/api/v1"))
        row = ttk.Frame(settings)
        row.pack(fill="x", pady=2)
        ttk.Label(row, text="Model", width=12).pack(side="left")
        self.model = ttk.Combobox(row, values=[
            "openrouter/free",
            "google/gemma-4-31b-it:free",
            "google/gemma-4-26b-a4b-it:free",
            "nvidia/nemotron-3.5-super-vl:free",
            "openai/gpt-4o-mini",
        ])
        self.model.set(cfg.get("model") or "openrouter/free")
        self.model.pack(fill="x", expand=True)
        self.api_key = self._field(settings, "API key", cfg.get("api_key", ""), show="•")

        self.log = tk.Text(self, height=18, font=("Consolas", 10))
        self.log.pack(fill="both", expand=True, padx=10, pady=10)

    def _field(self, parent, label, value, show=None):
        row = ttk.Frame(parent)
        row.pack(fill="x", pady=2)
        ttk.Label(row, text=label, width=12).pack(side="left")
        entry = ttk.Entry(row, show=show or "")
        entry.insert(0, value)
        entry.pack(fill="x", expand=True)
        return entry

    def say(self, msg):
        self.after(0, lambda: (self.log.insert("end", msg + "\n"),
                               self.log.see("end")))

    def start(self):
        cfg = {"base_url": self.base_url.get(), "model": self.model.get(),
               "api_key": self.api_key.get()}
        CONFIG.write_text(json.dumps(cfg), encoding="utf-8")
        if not cfg["api_key"] or not cfg["model"]:
            messagebox.showwarning("DeskPilot", "Set model + API key first.")
            return
        self.stop_flag.clear()
        self.start_btn.config(state="disabled")
        threading.Thread(target=self.run, args=(cfg,), daemon=True).start()

    def run(self, cfg):
        brain = Brain(cfg["base_url"], cfg["api_key"], cfg["model"])
        task = self.task.get()
        try:
            for step in range(30):
                if self.stop_flag.is_set():
                    self.say("Stopped by user.")
                    break
                w, h = core.screenshot(SHOT)
                plan = brain.decide(task, SHOT, w, h)
                self.say(f"[{step + 1}] {plan.get('thought', '')}")
                actions = plan.get("actions", [])
                for a in actions:
                    label = a["action"] + (f" len={len(a['text'])}" if a["action"] == "type" else "")
                    self.say(f"   {label} { {k: v for k, v in a.items() if k not in ('action', 'text')} }")
                if plan.get("done"):
                    self.say("Done.")
                    break
                if self.dry.get():
                    self.say("Dry-run: not executing. Untick dry-run to run for real.")
                    break
                if self.approve.get():
                    ok = []
                    done = threading.Event()

                    def ask():
                        ok.append(messagebox.askyesno(
                            "Approve actions?",
                            f"{plan.get('thought', '')}\n\n{len(actions)} action(s). Run them?"))
                        done.set()

                    self.after(0, ask)
                    done.wait()
                    if not ok or not ok[0]:
                        self.say("Rejected by user, stopping.")
                        break
                for a in actions:
                    if self.stop_flag.is_set():
                        break
                    core.run_action(a)
        except Exception as e:
            self.say(f"Error: {e}")
        finally:
            self.after(0, lambda: self.start_btn.config(state="normal"))


if __name__ == "__main__":
    App().mainloop()
