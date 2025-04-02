import sys
from PyQt5.QtWidgets import QApplication, QMainWindow, QLabel, QVBoxLayout, QWidget
from PyQt5.QtCore import Qt, QSize
from PyQt5.QtGui import QFont, QMovie

class RestartWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("SmartFit")
        self.setGeometry(100, 100, 300, 350)  # Adjusted height to fit GIF
        self.setStyleSheet("background-color: #f0f0f0;")  # Light gray background

        self.initUI()
    
    def initUI(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        layout = QVBoxLayout()
        layout.setAlignment(Qt.AlignCenter)

        # "Great Job!" Label
        self.label1 = QLabel("Great Job!", self)
        self.label1.setFont(QFont("Arial", 18, QFont.Bold))
        self.label1.setStyleSheet(
            "color: #0078D7; padding: 10px; border-radius: 8px;"
        )
        self.label1.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.label1)

        # Add GIF (Make sure the GIF file path is correct)
        self.gifLabel = QLabel(self)
        self.movie = QMovie("images/cat.gif")  # Provide the correct path to your GIF
        self.gifLabel.setMovie(self.movie)
        self.gifLabel.setAlignment(Qt.AlignCenter)

        # Resize the GIF (for example, to 200x200 pixels)
        self.movie.setScaledSize(QSize(200, 200))  # Resize the movie, not QPixmap
        self.movie.start()  # Start playing the GIF

        layout.addWidget(self.gifLabel)

        central_widget.setLayout(layout)

        # "Waiting for a Restart..." Label
        self.label2 = QLabel("Waiting for a Restart....", self)
        self.label2.setFont(QFont("Arial", 14))
        self.label2.setStyleSheet(
            "color: #333; padding: 12px; border-radius: 8px;"
        )
        self.label2.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.label2)

        

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = RestartWindow()
    window.show()
    sys.exit(app.exec_())
