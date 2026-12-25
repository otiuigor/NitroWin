"""Overlay de otimizacao (barra de progresso sobreposta na tela)."""

import threading
import tkinter as tk

from tkinter import ttk


class OptimizationOverlay:
    """Janela topmost com barra de otimizacao."""

    def __init__(self, root):
        self.root = root
        self.win = None
        self.bar = None
        self.label = None
        self._running = False

    def show(self, title="Otimizando...", total=100):
        if self.win is not None:
            try:
                self.win.destroy()
            except Exception:
                pass
        self.win = tk.Toplevel(self.root)
        self.win.title("NitroWin Overlay")
        self.win.geometry("400x80+20+20")
        self.win.configure(bg="#0b0d14")
        self.win.attributes("-topmost", True)
        self.win.attributes("-alpha", 0.92)
        self.win.overrideredirect(True)
        tk.Label(self.win, text=title, bg="#0b0d14", fg="#00e5ff",
                 font=("Segoe UI", 11, "bold")).pack(pady=(8, 4))
        self.bar = ttk.Progressbar(self.win, mode="determinate", length=360, maximum=total)
        self.bar.pack(pady=(0, 8))
        self.label = tk.Label(self.win, text="0%", bg="#0b0d14", fg="#8b93a8", font=("Segoe UI", 9))
        self.label.pack()
        self._running = True

    def update(self, value, text=None):
        if self.win is None:
            return
        try:
            self.bar["value"] = value
            pct = int(value)
            self.label.config(text=(text or (str(pct) + "%")))
            self.win.update_idletasks()
        except Exception:
            pass

    def hide(self):
        self._running = False
        if self.win is not None:
            try:
                self.win.destroy()
            except Exception:
                pass
            self.win = None
