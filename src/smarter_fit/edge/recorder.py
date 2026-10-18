"""Tkinter workout recording client with countdown timer and webcam capture."""

import json
import os
import random
import sys
import threading
import time
from pathlib import Path
import cv2
import tkinter as tk
from tkinter import font as tkfont
from PIL import Image, ImageTk
import requests

try:
    from smarter_fit.edge.config import EdgeConfig
    COMMAND_FILE = str(EdgeConfig.COMMAND_FILE)
    STATUS_FILE = str(EdgeConfig.STATUS_FILE)
except ImportError:
    _default_runtime = Path(__file__).resolve().parent.parent.parent.parent / ".runtime"
    _default_runtime.mkdir(parents=True, exist_ok=True)
    COMMAND_FILE = str(_default_runtime / "record_commands.json")
    STATUS_FILE = str(_default_runtime / "record_status.json")


class VideoThread(threading.Thread):
    def __init__(self):
        super().__init__()
        self._run_flag = True
        self.frames = []
        self.daemon = True  # Thread will be killed when main thread exits

    def run(self):
        cap = cv2.VideoCapture(0)
        while self._run_flag:
            ret, frame = cap.read()
            if ret:
                self.frames.append(frame.copy())
            else:
                break
            time.sleep(0.033)  # ~30 FPS
        cap.release()
        cv2.destroyAllWindows()

    def save_video(self, filename):
        if not self.frames:
            return False

        height, width = self.frames[0].shape[:2]
        fourcc = cv2.VideoWriter_fourcc(*'XVID')
        out = cv2.VideoWriter(filename, fourcc, 30.0, (width, height))

        for frame in self.frames:
            out.write(frame)

        out.release()
        return True

    def stop(self):
        self._run_flag = False


class CommandChecker:
    """Timer to check for command files periodically."""

    def __init__(self, callback):
        self.callback = callback
        self._run_flag = True
        self.thread = threading.Thread(target=self._check_loop, daemon=True)
        self.thread.start()

    def _check_loop(self):
        while self._run_flag:
            if os.path.exists(COMMAND_FILE):
                try:
                    with open(COMMAND_FILE, 'r') as f:
                        command_data = json.load(f)
                        command = command_data.get('command')
                        if command:
                            if self.callback:
                                self.callback(command)
                    os.remove(COMMAND_FILE)
                except (json.JSONDecodeError, IOError) as e:
                    print(f"Error reading command file: {e}")
            time.sleep(0.5)

    def stop(self):
        self._run_flag = False


class Window2(tk.Tk):
    """Recording window with workout timer and webcam feed."""

    def __init__(self, name="User"):
        super().__init__()
        self.title("SmartFit")
        self.width = 340
        self.height = 480
        self.name = name
        self.uid = sys.argv[2] if len(sys.argv) > 2 else "unknown"
        self.is_timer_finished = False
        self.is_restart_opened = False
        self.is_api_controlled = True

        if len(sys.argv) > 3 and sys.argv[3] == "--standalone":
            self.is_api_controlled = False
            print("Running in standalone mode - will handle restart.py opening")
        else:
            print("Running in API-controlled mode - API will handle restart.py")

        self.initUI()

        self.timerValue = 60
        self.timer_running = False

        self.command_checker = CommandChecker(self.handle_command)
        self.update_status("running", "Recording started")
        self.startRecording()

    def formatTime(self, seconds):
        mins = seconds // 60
        secs = seconds % 60
        return f"{mins:02d}:{secs:02d}"

    def update_timer(self):
        if self.timer_running:
            self.timerValue -= 1
            self.lcdNumber.config(text=self.formatTime(self.timerValue))

            if self.timerValue <= 0:
                self.timer_running = False
                self.stopRecording()
                self.update_status("completed", "Timer completed naturally")
            else:
                self.after(1000, self.update_timer)
        else:
            self.lcdNumber.config(text=self.formatTime(self.timerValue))

    def update_status(self, status, message=""):
        status_data = {
            "status": status,
            "name": self.name,
            "uid": getattr(self, 'uid', 'unknown'),
            "message": message,
            "timestamp": time.time(),
            "restart_opened": self.is_restart_opened
        }

        try:
            with open(STATUS_FILE, 'w') as f:
                json.dump(status_data, f)
        except IOError as e:
            print(f"Error writing status: {e}")

    def handle_command(self, command):
        print(f"Received command: {command}")

        if command == "stop":
            self.timer_running = False
            self.stopRecording()
        elif command == "status":
            status = "completed" if self.is_timer_finished else "running"
            self.update_status(status, f"Timer: {self.formatTime(self.timerValue)}")
        elif command == "restart_opened":
            self.is_restart_opened = True
            print("✅ API has opened restart.py")

    def startRecording(self):
        self.video_thread = VideoThread()
        self.video_thread.start()
        self.timer_running = True
        self.update_timer()

    def stopRecording(self):
        if hasattr(self, 'video_thread') and self.video_thread:
            video_filename = f"{self.name}_{random.randint(10000, 99999)}.avi"
            self.video_thread.stop()
            success = self.video_thread.save_video(video_filename)
            if success:
                print(f"✅ Video saved to {video_filename}")
                self.update_status("saved", f"Video saved as {video_filename}")
                time.sleep(1)
                self.update_status("completed", f"Timer expired naturally. Video: {video_filename}")
            else:
                print("⚠️ No frames captured, video not saved")
                self.update_status("error", "No frames captured, video not saved")
            self.video_thread = None

        self.lcdNumber.config(text="00:00")
        self.is_timer_finished = True
        self.after(1000, self.destroy)

    def on_closing(self):
        if not self.is_timer_finished and not self.is_restart_opened:
            if hasattr(self, 'video_thread') and self.video_thread:
                self.stopRecording()

        self.update_status("closed", "Window closed")

        if hasattr(self, 'command_checker'):
            self.command_checker.stop()

        self.destroy()

    def returnToMain(self):
        if hasattr(self, 'video_thread') and self.video_thread:
            self.video_thread.stop()
            self.video_thread = None

        self.update_status("logout", "User initiated logout")
        self.destroy()

    def initUI(self):
        self.geometry(f"{self.width}x{self.height}")
        self.resizable(False, False)
        self.protocol("WM_DELETE_WINDOW", self.on_closing)

        self.configure(bg="white")

        menu_frame = tk.Frame(self, bg="#b9cfdc", pady=5)
        menu_frame.pack(fill=tk.X, padx=10, pady=10)

        name_button = tk.Button(
            menu_frame,
            text=self.name,
            font=tkfont.Font(family="Noto Sans", size=12, weight="bold"),
            bg="#b9cfdc",
            fg="black",
            relief=tk.FLAT,
            padx=10
        )
        name_button.pack(side=tk.LEFT)

        timer_frame = tk.Frame(self, bg="white", pady=10)
        timer_frame.pack(fill=tk.BOTH, expand=True, padx=10)

        self.lcdNumber = tk.Label(
            timer_frame,
            text="01:00",
            font=tkfont.Font(family="DS-Digital", size=60),
            bg="#eaeaea",
            fg="black",
            width=8,
            height=2
        )
        self.lcdNumber.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)


if __name__ == '__main__':
    if os.path.exists(STATUS_FILE):
        os.remove(STATUS_FILE)
    if os.path.exists(COMMAND_FILE):
        os.remove(COMMAND_FILE)

    name = sys.argv[1] if len(sys.argv) > 1 else "User"

    app = Window2(name)
    app.mainloop()
