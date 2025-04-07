# restart.py (Tkinter Version)
import sys
import os
import tkinter as tk
from tkinter import font as tkfont
from PIL import Image, ImageTk
import threading
import time

class RestartWindow(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("SmartFit")
        self.geometry("300x350")
        self.configure(bg="#f0f0f0")  # Light gray background
        self.resizable(False, False)
        self.initUI()
   
    def initUI(self):
        # "Great Job!" Label
        title_font = tkfont.Font(family="Arial", size=18, weight="bold")
        self.label1 = tk.Label(self, text="Great Job!", font=title_font,
                              bg="#f0f0f0", fg="#0078D7", pady=10)
        self.label1.pack(pady=10)
        
        # Frame for GIF
        self.gif_frame = tk.Frame(self, bg="#f0f0f0")
        self.gif_frame.pack(pady=10)
        
        # Label for GIF
        self.gif_label = tk.Label(self.gif_frame, bg="#f0f0f0")
        self.gif_label.pack()
        
        # Load and play GIF if available
        gif_path = "images/cat.gif"
        if os.path.exists(gif_path):
            self.load_gif(gif_path)
        else:
            # Fallback if GIF not found
            self.gif_label.config(
                text="[Animation placeholder]",
                font=tkfont.Font(family="Arial", size=14),
                width=20, height=10,
                relief=tk.GROOVE
            )
            print(f"GIF not found at {gif_path}")
        
        # "Waiting for a Restart..." Label
        message_font = tkfont.Font(family="Arial", size=14)
        self.label2 = tk.Label(self, text="Waiting for a Restart....", font=message_font,
                              bg="#f0f0f0", fg="#333333", pady=12)
        self.label2.pack(pady=10)
    
    def load_gif(self, gif_path):
        """Load and animate a GIF file"""
        try:
            # Create an object to store frame data
            self.frames = []
            self.frame_count = 0
            self.current_frame = 0
            
            # Open the GIF file
            gif = Image.open(gif_path)
            # Resize GIF to 200x200
            width, height = 200, 200
            
            # Process all frames in the GIF
            try:
                while True:
                    # Copy and resize the current frame
                    current_frame = gif.copy()
                    current_frame = current_frame.resize((width, height), Image.LANCZOS)
                    self.frames.append(ImageTk.PhotoImage(current_frame))
                    self.frame_count += 1
                    # Go to next frame
                    gif.seek(gif.tell() + 1)
            except EOFError:
                # End of frames
                pass
            
            # If we have frames, start animation
            if self.frames:
                self.gif_label.config(image=self.frames[0])
                self.animate_gif(0)
        except Exception as e:
            print(f"Error loading GIF: {e}")
            # Fallback if GIF loading fails
            self.gif_label.config(
                text="[Animation unavailable]",
                font=tkfont.Font(family="Arial", size=14),
                width=20, height=10,
                relief=tk.GROOVE
            )
    
    def animate_gif(self, frame_index):
        """Animate the GIF by cycling through frames"""
        if not hasattr(self, 'frames') or not self.frames:
            return
            
        # Update to the next frame
        frame_index = (frame_index + 4) % self.frame_count
        self.gif_label.config(image=self.frames[frame_index])
        
        # Call this method again after a delay (for animation)
        self.after(100, self.animate_gif, frame_index)  # 100ms per frame

if __name__ == "__main__":
    app = RestartWindow()
    app.mainloop()