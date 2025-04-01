#record.py
import sys
import cv2
import time
import random
from PyQt5.QtGui import *
from PyQt5.QtCore import *
from PyQt5.QtWidgets import *
import requests, time

from mainApp import Window1

class VideoThread(QThread):
    def __init__(self):
        super().__init__()
        self._run_flag = True
        self.frames = []  # Store frames in array

    def run(self):
        cap = cv2.VideoCapture(1)  # Change to 0 or 1, depending on your camera
        while self._run_flag:
            ret, frame = cap.read()
            if ret:
                self.frames.append(frame.copy())  # Store frame in array ule (make a copy to be safe baka lang)
            else:
                break
            time.sleep(0.033) # For a smoother video
        cap.release()
        cv2.destroyAllWindows()

    def save_video(self, filename):
        if not self.frames:
            return False
        
        height, width = self.frames[0].shape[:2]
        fourcc = cv2.VideoWriter_fourcc(*'XVID')
        out = cv2.VideoWriter(filename, fourcc, 30.0, (width, height))
        
        # Write all stored frames to file
        for frame in self.frames:
            out.write(frame)
        
        out.release()
        return True

    def stop(self):
        self._run_flag = False
        self.wait()


class Window2(QMainWindow):
    def __init__(self, name="name"):
        super().__init__()
        self.title = "SmartFit"
        self.width = 340
        self.height = 480
        self.name = name  # Store name for display
        self.initUI()

        self.timerValue = 90  # countdown in seconds
        self.timer = QTimer()
        self.timer.timeout.connect(self.updateCountdown)
    
    def formatTime(self, seconds):
        hrs = seconds // 3600
        mins = (seconds % 3600) // 60
        secs = seconds % 60
        return f"{hrs:02d}:{mins:02d}:{secs:02d}"
    
    @pyqtSlot()
    def updateCountdown(self):
        self.timerValue += 1
        if self.timerValue <= 90:
            self.lcdNumber.display(self.formatTime(self.timerValue))
        else:
            self.timer.stop()
            self.saveAndStopVideo()

    def sync_timer():
        while True:
            try:
                response = requests.get("http://192.168.100.26:5000/syncTimer")
                if response.status_code == 200:
                    data = response.json()
                    print(f"Timer Synced: {data['time']}s, Running: {data['is_running']}")  # Debugging log
                
                    # You can save the data to a shared location if needed
                    # Example: Write to a file or database
                
                else:
                    print(f"Error syncing timer. Status Code: {response.status_code}")

            except requests.exceptions.RequestException as e:
                print(f"Error: {e}")

            time.sleep(.5)  # Wait before syncing again

    @pyqtSlot()
    def startTimer(self):
        self.startButton.hide()
        self.stopButton.show()
        self.timerValue = 1 
        self.lcdNumber.display(self.formatTime(self.timerValue))
        self.timer.start(1000)

        # Start video recording when called
        self.video_thread = VideoThread()
        self.video_thread.start()

        # Sync with Raspberry Pi API
        try:
            response = requests.post("http://192.168.100.26:5000/startTimer")
            if response.status_code == 200:
                print("✅ Timer started successfully.")
            else:
                print(f"⚠️ Failed to start timer: {response.json()}")
        except Exception as e:
            print(f"❌ Error while starting timer: {e}")
    
    @pyqtSlot()
    def stopTimer(self):
        self.startButton.show()
        self.stopButton.hide()
        self.timer.stop()
        
        self.saveAndStopVideo()
        
        # Reset timer display
        self.timerValue = 90
        self.lcdNumber.display(self.formatTime(self.timerValue))

         # Sync with Raspberry Pi API
        try:
            response = requests.post("http://192.168.100.26:5000/stopTimer")
            if response.status_code == 200:
                print("✅ Timer stopped successfully.")
            else:
                print(f"⚠️ Failed to stop timer: {response.json()}")
        except Exception as e:
            print(f"❌ Error while stopping timer: {e}")

    
    def saveAndStopVideo(self):
        if self.video_thread is not None:
            # Generate random filename
            video_filename = f"video_{random.randint(0, 99999)}.avi"
            
            # Stop recording first
            self.video_thread.stop()
            
            # Then save the video
            success = self.video_thread.save_video(video_filename)
            if success:
                print(f"Video saved to {video_filename}")
            else:
                print("Failed to save video, no frames captured")
            
            self.video_thread = None

    @pyqtSlot()
    def returnToMain(self):
        # Stop all instances of video capture, gg ule sa memoey yan
        if self.video_thread is not None:
            self.video_thread.stop()
            self.video_thread = None

        """Close the recording window and return to the main application."""
        try:
            # Notify the API that the user is logging out
            response = requests.post("http://192.168.100.26:5000/logout")
            if response.status_code == 200:
                print("✅ Successfully logged out.")
            else:
                print(f"⚠️ Logout failed: {response.json()}")

        except Exception as e:
            print(f"❌ Error during logout: {e}")
 
        self.cams = Window1() 
        self.cams.show()
        self.close()

    def initUI(self):
        self.setWindowTitle(self.title)
        self.setGeometry(100, 100, self.width, self.height)
        self.setFixedSize(self.width, self.height)

        # Set up the central widget with a style similar to the given code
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

        # Menu Bar area
        self.menuBarWidget = QWidget(self.centralwidget)
        menuLayout = QVBoxLayout(self.menuBarWidget)

        # Inner menu widget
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

        # name button (Now displays the name passed to the script)
        self.nameButton = QPushButton(self.name, self.menuInnerWidget)
        self.nameButton.setFont(QFont("Noto Sans", 12, QFont.Bold))
        self.nameButton.setStyleSheet(
            "QPushButton {"
            "   background-color: rgba(185,207,220,255);"
            "   color: rgb(0,0,0);"
            "}"
        )
        self.nameButton.setIcon(QIcon("../Images/feather/user-check.svg"))
        self.nameButton.setIconSize(QSize(20, 20))
        innerLayout.addWidget(self.nameButton)

        menuLayout.addWidget(self.menuInnerWidget)
        mainLayout.addWidget(self.menuBarWidget)

        # QR Holder area
        self.qrHolder = QWidget(self.centralwidget)
        qrLayout = QVBoxLayout(self.qrHolder)
        qrLayout.setContentsMargins(0, 0, 0, 0)

        # LCD Number display (for hh:mm:ss format)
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

        # Play widget with Start and Stop buttons
        self.playWidget = QWidget(self.qrHolder)
        self.playWidget.setFixedSize(316, 195)
        playLayout = QHBoxLayout(self.playWidget)
        playLayout.setContentsMargins(0, 0, 0, 0)

        # Start button
        self.startButton = QPushButton("Start", self.playWidget)
        self.startButton.setFont(QFont("Noto Sans", 12, QFont.Bold))
        self.startButton.setStyleSheet(
            "QPushButton {"
            "   background-color: rgba(52, 245, 39, 0.8);"
            "   border-width: 2px;"
            "   border-color: rgb(0,191,255);"
            "   border-radius: 7px;"
            "   padding: 4px;"
            "   color: rgb(0,0,0);"
            "}"
            "QPushButton:pressed {"
            "   background-color: rgba(12, 88, 7, 0.8);"
            "   color: rgb(255,255,255);"
            "}"
        )
        playLayout.addWidget(self.startButton)
        self.startButton.clicked.connect(self.startTimer)

        # Stop button
        self.stopButton = QPushButton("Stop", self.playWidget)
        self.stopButton.setFont(QFont("Noto Sans", 12, QFont.Bold))
        self.stopButton.setStyleSheet(
            "QPushButton {"
            "   background-color: rgba(252,87,83,255);"
            "   border-width: 2px;"
            "   border-color: rgb(0,191,255);"
            "   border-radius: 7px;"
            "   padding: 4px;"
            "   color: rgb(0,0,0);"
            "}"
            "QPushButton:pressed {"
            "   background-color: rgba(126,5,8,255);"
            "   color: rgb(255,255,255);"
            "}"
        )
        self.stopButton.hide()
        playLayout.addWidget(self.stopButton)
        qrLayout.addWidget(self.playWidget)
        mainLayout.addWidget(self.qrHolder)

        self.stopButton.clicked.connect(self.stopTimer)

if __name__ == '__main__':
    name = sys.argv[1] if len(sys.argv) > 1 else "name"  # Default to "name" if no argument is passed

    app = QApplication(sys.argv)
    window = Window2(name)
    window.show()
    sys.exit(app.exec_())
