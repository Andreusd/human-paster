"""Tkinter UI and letter-by-letter typing worker for HumanPaster."""

from __future__ import annotations

import random
import threading
import time
import tkinter as tk
from tkinter import messagebox, scrolledtext

from pynput.keyboard import Controller


def parse_delay_bounds(min_s: str, max_s: str) -> tuple[float, float] | None:
    try:
        lo = float(min_s.strip())
        hi = float(max_s.strip())
    except ValueError:
        return None
    if lo <= 0 or hi <= 0:
        return None
    if lo > hi:
        return None
    return lo, hi


class HumanPasterApp:
    def __init__(self) -> None:
        self.root = tk.Tk()
        self.root.title("HumanPaster")
        self.root.minsize(480, 360)

        self.stop_event = threading.Event()
        self._typing_thread: threading.Thread | None = None
        self._countdown_after_id: str | int | None = None

        self.status_var = tk.StringVar(value="Paste text, focus the target window, then Start.")

        self._build_ui()

    def _build_ui(self) -> None:
        pad = {"padx": 8, "pady": 4}

        text_frame = tk.Frame(self.root)
        text_frame.pack(fill=tk.BOTH, expand=True, **pad)

        tk.Label(text_frame, text="Text to type").pack(anchor=tk.W)
        self.text = scrolledtext.ScrolledText(text_frame, height=14, wrap=tk.WORD, font=("Segoe UI", 11))
        self.text.pack(fill=tk.BOTH, expand=True, pady=(2, 0))

        opts = tk.Frame(self.root)
        opts.pack(fill=tk.X, **pad)

        tk.Label(opts, text="Min delay (s) per key").grid(row=0, column=0, sticky=tk.W)
        self.min_delay_var = tk.StringVar(value="0.05")
        tk.Entry(opts, textvariable=self.min_delay_var, width=8).grid(row=0, column=1, padx=(4, 16))

        tk.Label(opts, text="Max delay (s) per key").grid(row=0, column=2, sticky=tk.W)
        self.max_delay_var = tk.StringVar(value="0.25")
        tk.Entry(opts, textvariable=self.max_delay_var, width=8).grid(row=0, column=3, padx=(4, 0))

        btn_row = tk.Frame(self.root)
        btn_row.pack(fill=tk.X, **pad)

        self.start_btn = tk.Button(btn_row, text="Start", command=self._on_start)
        self.start_btn.pack(side=tk.LEFT, padx=(0, 8))

        self.stop_btn = tk.Button(btn_row, text="Stop", command=self._on_stop, state=tk.DISABLED)
        self.stop_btn.pack(side=tk.LEFT)

        status = tk.Label(self.root, textvariable=self.status_var, anchor=tk.W, justify=tk.LEFT)
        status.pack(fill=tk.X, **pad)

        self._seed_text_from_clipboard()

    def _seed_text_from_clipboard(self) -> None:
        try:
            self.root.update_idletasks()
            data = self.root.clipboard_get()
        except tk.TclError:
            return
        if data:
            self.text.insert("1.0", data)

    def _set_busy(self, busy: bool) -> None:
        if busy:
            self.start_btn.config(state=tk.DISABLED)
            self.stop_btn.config(state=tk.NORMAL)
        else:
            self.start_btn.config(state=tk.NORMAL)
            self.stop_btn.config(state=tk.DISABLED)

    def _on_start(self) -> None:
        raw = self.text.get("1.0", "end-1c")
        if not raw.strip():
            messagebox.showinfo("HumanPaster", "Enter or paste some text first.")
            return

        bounds = parse_delay_bounds(self.min_delay_var.get(), self.max_delay_var.get())
        if bounds is None:
            messagebox.showerror(
                "HumanPaster",
                "Delays must be positive numbers and min must be ≤ max.",
            )
            return

        self.stop_event.clear()
        self._set_busy(True)
        self._schedule_countdown(3, raw, bounds)

    def _schedule_countdown(self, remaining: int, text: str, bounds: tuple[float, float]) -> None:
        if self.stop_event.is_set():
            self._finish_idle()
            return
        if remaining > 0:
            self.status_var.set(f"Starting in {remaining}s… focus the target window.")
            self._countdown_after_id = self.root.after(
                1000,
                lambda: self._schedule_countdown(remaining - 1, text, bounds),
            )
        else:
            self._countdown_after_id = None
            self.status_var.set("Typing…")
            self._typing_thread = threading.Thread(
                target=self._typing_worker,
                args=(text, bounds[0], bounds[1]),
                daemon=True,
            )
            self._typing_thread.start()

    def _on_stop(self) -> None:
        self.stop_event.set()
        if self._countdown_after_id is not None:
            self.root.after_cancel(self._countdown_after_id)
            self._countdown_after_id = None
            self._finish_idle()
            self.status_var.set("Cancelled.")

    def _typing_worker(self, text: str, min_s: float, max_s: float) -> None:
        try:
            controller = Controller()
            n = len(text)
            for i, ch in enumerate(text):
                if self.stop_event.is_set():
                    break
                controller.type(ch)
                if i + 1 < n and not self.stop_event.is_set():
                    time.sleep(random.uniform(min_s, max_s))

        finally:
            self.root.after(0, self._finish_idle)

    def _finish_idle(self) -> None:
        self._set_busy(False)
        if self.status_var.get() == "Typing…":
            self.status_var.set("Stopped." if self.stop_event.is_set() else "Done.")

    def run(self) -> None:
        self.root.mainloop()


def main() -> None:
    HumanPasterApp().run()


if __name__ == "__main__":
    main()
