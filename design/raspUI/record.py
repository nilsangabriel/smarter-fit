# record.py (Tkinter Version)
import sys
import cv2
import time
import random
import subprocess
import os
import json
import tkinter as tk
from tkinter import font as tkfont
import threading
import requests
from PIL import Image, ImageTk

# Constants for file-based communication
COMMAND_FILE = "record_commands.json"
STATUS_FILE = "record_status.json"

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
        # No need to call wait() as we'll just let the thread terminate

class CommandChecker:
    """Timer to check for command files periodically"""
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
                            # Use after() to safely call from the main thread
                            if self.callback:
                                self.callback(command)
                    # Delete the file after processing
                    os.remove(COMMAND_FILE)
                except (json.JSONDecodeError, IOError) as e:
                    print(f"Error reading command file: {e}")
            time.sleep(0.5)  # Check every 500ms
            
    def stop(self):
        self._run_flag = False

class Window2(tk.Tk):
    def __init__(self, name="User"):
        super().__init__()
        self.title("SmartFit")
        self.width = 340
        self.height = 480
        self.name = name
        self.uid = sys.argv[2] if len(sys.argv) > 2 else "unknown"
        self.is_timer_finished = False  # Initialize the flag here
        self.is_restart_opened = False  # Flag to track if restart.py has been opened
        self.is_api_controlled = True   # Assume API is controlling this instance
        
        # Check if we're running standalone or from API
        if len(sys.argv) > 3 and sys.argv[3] == "--standalone":
            self.is_api_controlled = False
            print("Running in standalone mode - will handle restart.py opening")
        else:
            print("Running in API-controlled mode - API will handle restart.py")
        
        self.initUI()

        self.timerValue = 60  # Countdown timer
        self.timer_running = False
        
        # Set up command checker
        self.command_checker = CommandChecker(self.handle_command)
        
        # Write initial status
        self.update_status("running", "Recording started")
        
        # Start recording immediately
        self.startRecording()

    def formatTime(self, seconds):
        mins = seconds // 60
        secs = seconds % 60
        return f"{mins:02d}:{secs:02d}"

    def update_timer(self):
        """Update timer display and check if timer should decrement"""
        if self.timer_running:
            self.timerValue -= 1
            self.lcdNumber.config(text=self.formatTime(self.timerValue))
            
            if self.timerValue <= 0:
                self.timer_running = False
                self.stopRecording()
                
                # Notify the timer has finished naturally
                self.update_status("completed", "Timer completed naturally")
            else:
                # Schedule next update after 1 second
                self.after(1000, self.update_timer)
        else:
            # If timer is stopped, just update display
            self.lcdNumber.config(text=self.formatTime(self.timerValue))

    def update_status(self, status, message=""):
        """Update the status file for the main API to read"""
        status_data = {
            "status": status,
            "name": self.name,
            "uid": getattr(self, 'uid', 'unknown'),  # Use the UID if available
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
        """Handle commands received from the command file"""
        print(f"Received command: {command}")
        
        # Must use after to ensure this runs on the main thread
        if command == "stop":
            self.timer_running = False
            self.stopRecording()
        elif command == "status":
            # Just update status file with current state
            status = "completed" if self.is_timer_finished else "running"
            self.update_status(status, f"Timer: {self.formatTime(self.timerValue)}")
        elif command == "restart_opened":
            # API is telling us it has opened restart.py
            self.is_restart_opened = True
            print("✅ API has opened restart.py")

    def startRecording(self):
        """Starts the recording immediately."""
        self.video_thread = VideoThread()
        self.video_thread.start()
        self.timer_running = True
        self.update_timer()  # Start timer updates

    def stopRecording(self):
        """Stops recording and saves the video when the timer reaches 00:00, then closes the window."""
        if hasattr(self, 'video_thread') and self.video_thread:
            video_filename = f"{self.name}_{random.randint(10000, 99999)}.avi"
            self.video_thread.stop()
            success = self.video_thread.save_video(video_filename)
            if success:
                print(f"✅ Video saved to {video_filename}")
            
                # First update status as "saved" to trigger the file upload
                self.update_status("saved", f"Video saved as {video_filename}")
            
                # Give the status_monitor a chance to detect the "saved" status
                time.sleep(1)
            
                # Then update to "completed" for other processing
                self.update_status("completed", f"Timer expired naturally. Video: {video_filename}")
            else:
                print("⚠️ No frames captured, video not saved")
                self.update_status("error", "No frames captured, video not saved")
            self.video_thread = None

        # Keep the timer at 00:00
        self.lcdNumber.config(text="00:00")

        # Set flag to indicate the timer has finished and the window is being closed
        self.is_timer_finished = True
    
        self.after(1000, self.destroy)  # Close the window after a delay

    def on_closing(self):
        """Handles cleanup when the window is closed."""
        if not self.is_timer_finished and not self.is_restart_opened:
            if hasattr(self, 'video_thread') and self.video_thread:
                self.stopRecording()
        
        # Update status file to indicate window is closing
        self.update_status("closed", "Window closed")
        
        # Clean up the command checker
        if hasattr(self, 'command_checker'):
            self.command_checker.stop()
            
        self.destroy()

    def returnToMain(self):
        """Handles user logout, stops recording (without saving), and returns to main menu."""
        if hasattr(self, 'video_thread') and self.video_thread:
            self.video_thread.stop()
            self.video_thread = None
            
        # Update status to indicate logout
        self.update_status("logout", "User initiated logout")
            
        self.destroy()

    def initUI(self):
        self.geometry(f"{self.width}x{self.height}")
        self.resizable(False, False)
        self.protocol("WM_DELETE_WINDOW", self.on_closing)  # Handle window close event
        
        # Configure the main window with a white background
        self.configure(bg="white")
        
        # Menu Bar (top part)
        menu_frame = tk.Frame(self, bg="#b9cfdc", pady=5)
        menu_frame.pack(fill=tk.X, padx=10, pady=10)
        
        # Create a custom button style for the name button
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
        
        # LCD Timer Display (middle part)
        timer_frame = tk.Frame(self, bg="white", pady=10)
        timer_frame.pack(fill=tk.BOTH, expand=True, padx=10)
        
        self.lcdNumber = tk.Label(
            timer_frame, 
            text="01:00",  # Initial timer value
            font=tkfont.Font(family="DS-Digital", size=60),  # LCD-like font
            bg="#eaeaea",
            fg="black",
            width=8,
            height=2
        )
        self.lcdNumber.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)

if __name__ == '__main__':
    # Clean up any existing status files
    if os.path.exists(STATUS_FILE):
        os.remove(STATUS_FILE)
    if os.path.exists(COMMAND_FILE):
        os.remove(COMMAND_FILE)
    
    name = sys.argv[1] if len(sys.argv) > 1 else "User"
    
    # Start the Tk application
    app = Window2(name)
    app.mainloop()