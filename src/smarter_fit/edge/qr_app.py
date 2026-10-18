"""Tkinter onboarding UI displaying user session QR code."""

import os
import sys
import uuid
from pathlib import Path
import tkinter as tk
from tkinter import font as tkfont
from PIL import Image, ImageTk
import qrcode

try:
    from smarter_fit.edge.config import EdgeConfig
    DEFAULT_QR_PATH = EdgeConfig.QR_CODE_PATH
except ImportError:
    DEFAULT_QR_PATH = Path(__file__).resolve().parent.parent.parent.parent / ".runtime" / "GeneratedQRCode.png"


class Window1(tk.Tk):
    """Main window displaying QR code for user authentication."""

    def __init__(self, qr_code_path=None):
        super().__init__()
        self.title("SmartFit")
        self.qr_code_path = Path(qr_code_path or DEFAULT_QR_PATH)
        self.initUI()

    def initUI(self):
        self.geometry("350x450")
        self.configure(bg="white")

        # Title Label
        title_font = tkfont.Font(family="Arial", size=16, weight="bold")
        self.title_label = tk.Label(
            self,
            text="Welcome to SmartFit!",
            font=title_font,
            bg="#0078D7",
            fg="white",
            padx=10,
            pady=10
        )
        self.title_label.pack(pady=10)

        # QR Title
        qr_title_font = tkfont.Font(family="Arial", size=14, weight="bold")
        self.qr_title = tk.Label(
            self,
            text="Scan the QR Code",
            font=qr_title_font,
            fg="#333333",
            bg="white"
        )
        self.qr_title.pack(pady=5)

        # Frame for QR Code with border
        self.qr_frame = tk.Frame(self, bd=2, relief=tk.SOLID, bg="#0078D7", padx=10, pady=10)
        self.qr_frame.pack(pady=10)

        # QR Label inside the frame
        self.qr_label = tk.Label(self.qr_frame, bg="white")
        self.qr_label.pack()

        # Regenerate Button
        button_font = tkfont.Font(family="Arial", size=10, weight="bold")
        self.regenerate_button = tk.Button(
            self,
            text="Regenerate QR Code",
            font=button_font,
            bg="#0078D7",
            fg="white",
            padx=8,
            pady=8,
            command=self.regenerateQRCode,
            relief=tk.FLAT
        )
        self.regenerate_button.pack(pady=10)

        # Generate session ID & QR code
        session_id = self.generateSessionID()
        self.generateQRCode(session_id)
        self.updateQRImage()

    def generateSessionID(self) -> str:
        """Generate a unique session ID."""
        return str(uuid.uuid4())

    def generateQRCode(self, data: str):
        """Generate a QR code image and persist it to disk."""
        self.qr_code_path.parent.mkdir(parents=True, exist_ok=True)

        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=4,
        )
        qr.add_data(data)
        qr.make(fit=True)
        img = qr.make_image(fill="black", back_color="white")
        img.save(str(self.qr_code_path))

    def updateQRImage(self):
        """Load generated QR code into Tkinter image label."""
        try:
            img = Image.open(str(self.qr_code_path))
            img = img.resize((200, 200), Image.LANCZOS)
            self.qr_image = ImageTk.PhotoImage(img)
            self.qr_label.configure(image=self.qr_image)
            self.qr_label.image = self.qr_image
        except Exception as e:
            print(f"Error loading QR image: {e}")

    def regenerateQRCode(self):
        """Regenerate session ID and refresh QR code view."""
        new_session_id = self.generateSessionID()
        self.generateQRCode(new_session_id)
        self.updateQRImage()


if __name__ == '__main__':
    app = Window1()
    app.mainloop()
