import sys
import qrcode
import uuid
from PyQt5.QtGui import QPixmap, QFont
from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QApplication, QLabel, QVBoxLayout, QWidget, QMainWindow, QPushButton

class Window1(QMainWindow):
    def __init__(self):
        super().__init__()
        self.title = "SmartFit"
        self.qr_code_path = "Images/GeneratedQRCode.png"
        self.initUI()

    def initUI(self):
        self.setWindowTitle(self.title)
        self.setGeometry(100, 100, 350, 450)
        self.setStyleSheet("background-color: white;")

        self.centralwidget = QWidget(self)
        self.setCentralWidget(self.centralwidget)

        layout = QVBoxLayout(self.centralwidget)
        layout.setAlignment(Qt.AlignCenter)

        self.titleLabel = QLabel("Welcome to SmartFit!")
        self.titleLabel.setAlignment(Qt.AlignCenter)
        self.titleLabel.setFont(QFont("Arial", 16, QFont.Bold))
        self.titleLabel.setStyleSheet(
        "background-color: #0078D7; color: white; padding: 10px; border-radius: 5px;"
        )

        layout.addWidget(self.titleLabel)


        self.qrTitle = QLabel("Scan the QR Code")
        self.qrTitle.setAlignment(Qt.AlignCenter)
        self.qrTitle.setFont(QFont("Arial", 14, QFont.Bold))
        self.qrTitle.setStyleSheet("color: #333;")

        self.qrLabel = QLabel()
        self.qrLabel.setAlignment(Qt.AlignCenter)
        self.qrLabel.setStyleSheet("border: 2px solid #0078D7; padding: 10px; border-radius: 10px;")

        self.regenerateButton = QPushButton("Regenerate QR Code")
        self.regenerateButton.setFont(QFont("Arial", 10, QFont.Bold))
        self.regenerateButton.setStyleSheet(
            "background-color: #0078D7; color: white; padding: 8px; border-radius: 5px;"
            "border: none;"
        )
        self.regenerateButton.clicked.connect(self.regenerateQRCode)

        layout.addWidget(self.qrTitle)
        layout.addWidget(self.qrLabel)
        layout.addWidget(self.regenerateButton)

        # Generate session ID & QR code
        session_id = self.generateSessionID()
        self.generateQRCode(session_id)
        self.updateQRImage()

        self.show()

    def generateSessionID(self):
        """Generates a unique session ID."""
        return str(uuid.uuid4())  # Generate unique session ID

    def generateQRCode(self, data):
        """Generates a QR code and saves it as an image."""
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=4,
        )
        qr.add_data(data)
        qr.make(fit=True)

        img = qr.make_image(fill="black", back_color="white")
        img.save(self.qr_code_path)

    def updateQRImage(self):
        """Loads the generated QR code and updates the QLabel."""
        qr_pixmap = QPixmap(self.qr_code_path)
        self.qrLabel.setPixmap(qr_pixmap.scaled(200, 200, Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def regenerateQRCode(self):
        """Generates a new QR code and updates the display."""
        new_session_id = self.generateSessionID()
        self.generateQRCode(new_session_id)
        self.updateQRImage()

if __name__ == '__main__':
    app = QApplication(sys.argv)
    ex = Window1()
    sys.exit(app.exec_())
