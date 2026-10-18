"""Tkinter post-workout completion screen with animated GIF celebration."""

import os
import sys
from pathlib import Path
import tkinter as tk
from tkinter import font as tkfont
from PIL import Image, ImageTk

try:
    from smarter_fit.edge.config import EdgeConfig
    DEFAULT_GIF_PATH = EdgeConfig.CAT_GIF_PATH
except ImportError:
    DEFAULT_GIF_PATH = Path(__file__).resolve().parent.parent.parent.parent / "assets" / "images" / "cat.gif"


class RestartWindow(tk.Tk):
    """Completion screen awaiting user workout restart."""

    def __init__(self, gif_path=None):
        super().__init__()
        self.title("SmartFit")
        self.geometry("300x350")
        self.configure(bg="#f0f0f0")
        self.resizable(False, False)
        self.gif_path = Path(gif_path or DEFAULT_GIF_PATH)
        self.initUI()

    def initUI(self):
        title_font = tkfont.Font(family="Arial", size=18, weight="bold")
        self.label1 = tk.Label(
            self,
            text="Great Job!",
            font=title_font,
            bg="#f0f0f0",
            fg="#0078D7",
            pady=10
        )
        self.label1.pack(pady=10)

        # Frame for GIF
        self.gif_frame = tk.Frame(self, bg="#f0f0f0")
        self.gif_frame.pack(pady=10)

        # Label for GIF
        self.gif_label = tk.Label(self.gif_frame, bg="#f0f0f0")
        self.gif_label.pack()

        if self.gif_path.exists():
            self.load_gif(str(self.gif_path))
        else:
            self.gif_label.config(
                text="[Animation placeholder]",
                font=tkfont.Font(family="Arial", size=14),
                width=20,
                height=10,
                relief=tk.GROOVE
            )
            print(f"GIF not found at {self.gif_path}")

        message_font = tkfont.Font(family="Arial", size=14)
        self.label2 = tk.Label(
            self,
            text="Waiting for a Restart....",
            font=message_font,
            bg="#f0f0f0",
            fg="#333333",
            pady=12
        )
        self.label2.pack(pady=10)

    def load_gif(self, gif_path: str):
        """Load and animate GIF frames."""
        try:
            self.frames = []
            self.frame_count = 0
            self.current_frame = 0

            gif = Image.open(gif_path)
            width, height = 200, 200

            try:
                while True:
                    current_frame = gif.copy()
                    current_frame = current_frame.resize((width, height), Image.LANCZOS)
                    self.frames.append(ImageTk.PhotoImage(current_frame))
                    self.frame_count += 1
                    gif.seek(gif.tell() + 1)
            except EOFError:
                pass

            if self.frames:
                self.gif_label.config(image=self.frames[0])
                self.animate_gif(0)
        except Exception as e:
            print(f"Error loading GIF: {e}")
            self.gif_label.config(
                text="[Animation unavailable]",
                font=tkfont.Font(family="Arial", size=14),
                width=20,
                height=10,
                relief=tk.GROOVE
            )

    def animate_gif(self, frame_index: int):
        """Animate GIF by cycling through frames."""
        if not hasattr(self, 'frames') or not self.frames:
            return

        frame_index = (frame_index + 4) % self.frame_count
        self.gif_label.config(image=self.frames[frame_index])
        self.after(100, self.animate_gif, frame_index)


if __name__ == "__main__":
    app = RestartWindow()
    app.mainloop()
