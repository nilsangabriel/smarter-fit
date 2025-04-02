import sys
import cv2
import time
import random
import subprocess
import os
import json
from PyQt5.QtGui import *
from PyQt5.QtCore import *
from PyQt5.QtWidgets import *
import requests

from mainApp import Window1

# Constants for file-based communication
COMMAND_FILE = "record_commands.json"
STATUS_FILE = "record_status.json"

class VideoThread(QThread):
    def __init__(self):
        super().__init__()
        self._run_flag = True
        self.frames = []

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
        self.wait()

class CommandChecker(QTimer):
    """Timer to check for command files periodically"""
    command_received = pyqtSignal(str)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.timeout.connect(self.check_command_file)
        self.start(500)  # Check every 500ms
        
    def check_command_file(self):
        if os.path.exists(COMMAND_FILE):
            try:
                with open(COMMAND_FILE, 'r') as f:
                    command_data = json.load(f)
                    command = command_data.get('command')
                    if command:
                        self.command_received.emit(command)
                # Delete the file after processing
                os.remove(COMMAND_FILE)
            except (json.JSONDecodeError, IOError) as e:
                print(f"Error reading command file: {e}")

class Window2(QMainWindow):
    def __init__(self, name="User"):
        super().__init__()
        self.title = "SmartFit"
        self.width = 340
        self.height = 480
        self.name = name
        self.is_timer_finished = False  # Initialize the flag here
        self.is_restart_opened = False  # Flag to track if restart.py has been opened
        self.is_api_controlled = True   # Assume API is controlling this instance
        self.initUI()

        self.timerValue = 90  # Countdown timer
        self.timer = QTimer()
        self.timer.timeout.connect(self.updateCountdown)

        # Set up command checker
        self.command_checker = CommandChecker(self)
        self.command_checker.command_received.connect(self.handle_command)
        
        # Write initial status
        self.update_status("running", "Recording started")
        
        # Start recording immediately
        self.startRecording()

    def formatTime(self, seconds):
        mins = seconds // 60
        secs = seconds % 60
        return f"{mins:02d}:{secs:02d}"

    def updateCountdown(self):
        """Counts down from 90 seconds while recording."""
        self.timerValue -= 1
        self.lcdNumber.display(self.formatTime(self.timerValue))

        if self.timerValue <= 0:
            self.timer.stop()
            self.stopRecording()
            
            # Notify the timer has finished naturally
            self.update_status("completed", "Timer completed naturally")

    def update_status(self, status, message=""):
        """Update the status file for the main API to read"""
        status_data = {
            "status": status,
            "name": self.name,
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
        
        if command == "stop":
            self.timer.stop()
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
        self.timer.start(1000)  # Start 90-second countdown

    def stopRecording(self):
        """Stops recording and saves the video when the timer reaches 00:00, then closes the window."""
        if self.video_thread:
            video_filename = f"{name}_{random.randint(10000, 99999)}.avi"
            self.video_thread.stop()
            success = self.video_thread.save_video(video_filename)
            if success:
                print(f"✅ Video saved to {video_filename}")
                self.update_status("saved", f"Video saved as {video_filename}")
            else:
                print("⚠️ No frames captured, video not saved")
                self.update_status("error", "No frames captured, video not saved")
            self.video_thread = None

        # Keep the timer at 00:00
        self.lcdNumber.display("00:00")

        # Set flag to indicate the timer has finished and the window is being closed
        self.is_timer_finished = True

        # Important: Let the API handle opening restart.py if we're API controlled
        if not self.is_api_controlled and not self.is_restart_opened:
            # Only open restart.py ourselves if we're running standalone
            try:
                subprocess.Popen(["python", "restart.py"])
                print("✅ Opening restart.py...")
                self.is_restart_opened = True
                self.update_status("restart_opened", "Restart.py opened by record.py")
            except Exception as e:
                print(f"❌ Error opening restart.py: {e}")
        
        self.close()  # Close the current window

    def closeEvent(self, event):
        """Handles cleanup when the window is closed."""
        if not self.is_timer_finished and not self.is_restart_opened:
            if hasattr(self, 'video_thread') and self.video_thread:
                self.stopRecording()
        
        # Update status file to indicate window is closing
        self.update_status("closed", "Window closed")
            
        event.accept()  # Close the current window

    def returnToMain(self):
        """Handles user logout, stops recording (without saving), and returns to main menu."""
        if self.video_thread is not None:
            self.video_thread.stop()
            self.video_thread = None
            
        # Update status to indicate logout
        self.update_status("logout", "User initiated logout")
            
        self.close()

    def initUI(self):
        self.setWindowTitle(self.title)
        self.setGeometry(100, 100, self.width, self.height)
        self.setFixedSize(self.width, self.height)

        self.centralwidget = QWidget(self)
        self.centralwidget.setStyleSheet(
            "QWidget {"
            "   background-color: rgb(255,255,255);"
            "   border-width: 2px;"
            "   border-color: rgb(0,191,255);"
            "   border-radius: 15px;"
            "   padding: 4px;"
            "}"
        )
        self.setCentralWidget(self.centralwidget)
        mainLayout = QVBoxLayout(self.centralwidget)

        # Menu Bar
        self.menuBarWidget = QWidget(self.centralwidget)
        menuLayout = QVBoxLayout(self.menuBarWidget)

        self.menuInnerWidget = QWidget(self.menuBarWidget)
        self.menuInnerWidget.setFont(QFont("Segoe UI", 7))
        self.menuInnerWidget.setStyleSheet(
            "QWidget {"
            "   background-color: rgba(185,207,220,255);"
            "   border-radius: 7px;"
            "}"
        )
        innerLayout = QHBoxLayout(self.menuInnerWidget)
        innerLayout.setContentsMargins(0, 0, 0, 0)

        self.nameButton = QPushButton(self.name, self.menuInnerWidget)
        self.nameButton.setFont(QFont("Noto Sans", 12, QFont.Bold))
        self.nameButton.setStyleSheet(
            "QPushButton {"
            "   background-color: rgba(185,207,220,255);"
            "   color: rgb(0,0,0);"
            "}"
        )
        
        # Check if we're running standalone or from API
        if len(sys.argv) > 2 and sys.argv[2] == "--standalone":
            self.is_api_controlled = False
            print("Running in standalone mode - will handle restart.py opening")
        else:
            print("Running in API-controlled mode - API will handle restart.py")
        
        # Fix the path issue for the icon by handling missing icons gracefully
        icon_path = "../Images/feather/user-check.svg"
        if os.path.exists(icon_path):
            self.nameButton.setIcon(QIcon(icon_path))
        else:
            print(f"Icon not found at {icon_path}, using text-only button")
            
        self.nameButton.setIconSize(QSize(20, 20))
        innerLayout.addWidget(self.nameButton)

        menuLayout.addWidget(self.menuInnerWidget)
        mainLayout.addWidget(self.menuBarWidget)

        # LCD Timer Display
        self.qrHolder = QWidget(self.centralwidget)
        qrLayout = QVBoxLayout(self.qrHolder)
        qrLayout.setContentsMargins(0, 0, 0, 0)

        self.lcdNumber = QLCDNumber(self.qrHolder)
        self.lcdNumber.setSegmentStyle(QLCDNumber.Flat)
        self.lcdNumber.setSizePolicy(QSizePolicy.Minimum, QSizePolicy.MinimumExpanding)
        self.lcdNumber.setStyleSheet(
            "QLCDNumber {"
            "   color: rgb(0,0,0);"
            "   background-color: rgba(73, 79, 97, 0.24);"
            "}"
        )
        qrLayout.addWidget(self.lcdNumber)
        mainLayout.addWidget(self.qrHolder)

if __name__ == '__main__':
    # Clean up any existing status files
    if os.path.exists(STATUS_FILE):
        os.remove(STATUS_FILE)
    if os.path.exists(COMMAND_FILE):
        os.remove(COMMAND_FILE)
    
    name = sys.argv[1] if len(sys.argv) > 1 else "User"
    
    # Start the Qt application
    app = QApplication(sys.argv)
    window = Window2(name)
    window.show()
    sys.exit(app.exec_())