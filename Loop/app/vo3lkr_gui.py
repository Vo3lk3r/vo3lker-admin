from __future__ import annotations

import json
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

from app._cfg import load_json
from app._cfg import repo_root as repo_root_from_paths
from app.launcher import approve_gate_c, autopilot_off, launch_in_terminal, risk_level, set_flag

PACK_ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = PACK_ROOT / "state" / "supervisor_state.json"


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("VO3LK3R — FINAL CORE GUI")
        self.geometry("1040x660")
        self.paths = load_json("paths.json")
        self.repo_root = repo_root_from_paths(self.paths)
        if not self.repo_root.exists():
            messagebox.showerror("Config Error", f"repo_root existiert nicht:\n{self.repo_root}")
            self.destroy()
            return
        self.agents = load_json("agents.json").get("agents", [])
        self._ui()
        self.refresh()

    def _ui(self):
        top = ttk.Frame(self)
        top.pack(fill="x", padx=10, pady=10)
        ttk.Label(top, text=f"Repo: {self.repo_root}", font=("Segoe UI", 10)).pack(anchor="w")
        bar = ttk.Frame(top)
        bar.pack(fill="x", pady=8)
        ttk.Button(bar, text="Supervisor (Firewall)", command=self.start_supervisor).pack(side="left", padx=5)
        ttk.Button(bar, text="Money Radar: Daily Top-1", command=self.daily_top1).pack(side="left", padx=5)
        ttk.Button(bar, text="YT Plan", command=self.yt_plan).pack(side="left", padx=5)
        ttk.Button(bar, text="Weekly Report", command=self.weekly_report).pack(side="left", padx=5)
        ttk.Button(bar, text="Reflection Report", command=self.reflection).pack(side="left", padx=5)
        ttk.Button(bar, text="Refresh", command=self.refresh).pack(side="left", padx=5)
        ttk.Button(bar, text="STOP (AUTOPILOT_OFF)", command=lambda: self.set_autopilot(True)).pack(
            side="right", padx=5
        )

        flags = ttk.Frame(top)
        flags.pack(fill="x")
        self.autopilot_var = tk.StringVar()
        self.gatec_var = tk.StringVar()
        ttk.Label(flags, textvariable=self.autopilot_var).pack(side="left", padx=5)
        ttk.Label(flags, textvariable=self.gatec_var).pack(side="left", padx=15)
        ttk.Button(flags, text="Gate-C AN", command=lambda: self.set_gatec(True)).pack(side="right", padx=5)
        ttk.Button(flags, text="Gate-C AUS", command=lambda: self.set_gatec(False)).pack(side="right", padx=5)
        ttk.Button(flags, text="Not-Aus AUS", command=lambda: self.set_autopilot(False)).pack(side="right", padx=5)

        mid = ttk.Panedwindow(self, orient="horizontal")
        mid.pack(fill="both", expand=True, padx=10, pady=10)
        left = ttk.Labelframe(mid, text="Agenten (klicken)")
        right = ttk.Labelframe(mid, text="Status")
        mid.add(left, weight=1)
        mid.add(right, weight=2)

        self.listbox = tk.Listbox(left, height=24)
        for a in self.agents:
            self.listbox.insert("end", f"{a.get('id')} | {a.get('risk')} | {a.get('area')} | {a.get('name')}")
        self.listbox.pack(fill="both", expand=True, padx=8, pady=8)
        ttk.Button(left, text="Start ausgewählt", command=self.start_selected).pack(fill="x", padx=8, pady=(0, 8))

        self.tree = ttk.Treeview(
            right, columns=("id", "status", "risk", "restarts", "name"), show="headings", height=18
        )
        for col, w in [("id", 50), ("status", 90), ("risk", 60), ("restarts", 80), ("name", 620)]:
            self.tree.heading(col, text=col.upper())
            self.tree.column(col, width=w, anchor="w")
        self.tree.pack(fill="both", expand=True, padx=8, pady=8)

    def refresh(self):
        ao = "ON (STOP)" if autopilot_off(self.repo_root) else "OFF (OK)"
        gc = "ON" if approve_gate_c(self.repo_root) else "OFF"
        self.autopilot_var.set(f"AUTOPILOT_OFF: {ao}")
        self.gatec_var.set(f"APPROVE_GATE_C: {gc}")
        for item in self.tree.get_children():
            self.tree.delete(item)
        if STATE_PATH.exists():
            st = json.loads(STATE_PATH.read_text(encoding="utf-8", errors="ignore"))
            agents = st.get("agents", {})
            rows = []
            for _id, a in agents.items():
                rows.append(
                    (_id, a.get("status", "?"), a.get("risk", "?"), str(a.get("restarts", 0)), a.get("name", ""))
                )
            rows.sort(key=lambda r: (r[1] != "running", r[0]))
            for r in rows:
                self.tree.insert("", "end", values=r)

    def set_autopilot(self, on: bool):
        set_flag(self.repo_root, "AUTOPILOT_OFF", on)
        self.refresh()

    def set_gatec(self, on: bool):
        set_flag(self.repo_root, "APPROVE_GATE_C", on)
        self.refresh()

    def start_supervisor(self):
        if autopilot_off(self.repo_root):
            messagebox.showwarning("SAFE STOP", "AUTOPILOT_OFF aktiv.")
            return
        launch_in_terminal(
            self.paths,
            self.repo_root,
            "VO3LK3R — SUPERVISOR",
            ["python", "FINAL_CORE/tools/supervisor_firewall.py", "--mode", "standard"],
        )

    def daily_top1(self):
        launch_in_terminal(
            self.paths,
            self.repo_root,
            "VO3LK3R — DAILY TOP1",
            ["python", "FINAL_CORE/tools/money_radar.py", "--mode", "daily_top1"],
        )

    def yt_plan(self):
        launch_in_terminal(
            self.paths,
            self.repo_root,
            "VO3LK3R — YT PLAN",
            ["python", "FINAL_CORE/tools/youtube_factory_runner.py", "--mode", "plan"],
        )

    def weekly_report(self):
        launch_in_terminal(
            self.paths, self.repo_root, "VO3LK3R — WEEKLY REPORT", ["python", "FINAL_CORE/tools/weekly_report.py"]
        )

    def reflection(self):
        launch_in_terminal(
            self.paths,
            self.repo_root,
            "VO3LK3R — REFLECTION",
            ["python", "FINAL_CORE/tools/reflection_engine.py", "--format", "md"],
        )

    def start_selected(self):
        sel = self.listbox.curselection()
        if not sel:
            return
        idx = sel[0]
        a = self.agents[idx]
        if autopilot_off(self.repo_root):
            messagebox.showwarning("SAFE STOP", "AUTOPILOT_OFF aktiv.")
            return
        r = str(a.get("risk", "R2"))
        if risk_level(r) >= 3 and not approve_gate_c(self.repo_root):
            messagebox.showwarning("Gate-C BLOCK", f"{r} blockiert. Gate-C AN nur wenn nötig.")
            return
        launch_in_terminal(self.paths, self.repo_root, f"VO3LK3R — {a.get('name')}", a.get("command", []))


if __name__ == "__main__":
    App().mainloop()
