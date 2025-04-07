# mainApp.py (Tkinter Version)
import sys
import os
import qrcode
import uuid
import tkinter as tk
from tkinter import font as tkfont
from PIL import Image, ImageTk

class Window1(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("SmartFit")
        self.qr_code_path = "Images/GeneratedQRCode.png"
        self.initUI()
    
    def initUI(self):
        self.geometry("350x450")
        self.configure(bg="white")
        
        # Title Label
        title_font = tkfont.Font(family="Arial", size=16, weight="bold")
        self.title_label = tk.Label(self, text="Welcome to SmartFit!", font=title_font,
                                   bg="#0078D7", fg="white", padx=10, pady=10)
        self.title_label.pack(pady=10)
        
        # QR Title
        qr_title_font = tkfont.Font(family="Arial", size=14, weight="bold")
        self.qr_title = tk.Label(self, text="Scan the QR Code", font=qr_title_font,
                                fg="#333333", bg="white")
        self.qr_title.pack(pady=5)
        
        # Frame for QR Code with border
        self.qr_frame = tk.Frame(self, bd=2, relief=tk.SOLID, bg="#0078D7", padx=10, pady=10)
        self.qr_frame.pack(pady=10)
        
        # QR Label inside the frame
        self.qr_label = tk.Label(self.qr_frame, bg="white")
        self.qr_label.pack()
        
        # Regenerate Button
        button_font = tkfont.Font(family="Arial", size=10, weight="bold")
        self.regenerate_button = tk.Button(self, text="Regenerate QR Code", font=button_font,
                                         bg="#0078D7", fg="white", padx=8, pady=8,
                                         command=self.regenerateQRCode, relief=tk.FLAT)
        self.regenerate_button.pack(pady=10)
        
        # Generate session ID & QR code
        session_id = self.generateSessionID()
        self.generateQRCode(session_id)
        self.updateQRImage()
    
    def generateSessionID(self):
        """Generates a unique session ID."""
        return str(uuid.uuid4())  # Generate unique session ID
    
    def generateQRCode(self, data):
        """Generates a QR code and saves it as an image."""
        # Make sure directory exists
        os.makedirs(os.path.dirname(self.qr_code_path), exist_ok=True)
        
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
        """Loads the generated QR code and updates the Label."""
        try:
            # Open the image file
            img = Image.open(self.qr_code_path)
            # Resize image
            img = img.resize((200, 200), Image.LANCZOS)
            # Convert to PhotoImage
            self.qr_image = ImageTk.PhotoImage(img)
            # Update label
            self.qr_label.configure(image=self.qr_image)
            self.qr_label.image = self.qr_image  # Keep a reference!
        except Exception as e:
            print(f"Error loading QR image: {e}")
    
    def regenerateQRCode(self):
        """Generates a new QR code and updates the display."""
        new_session_id = self.generateSessionID()
        self.generateQRCode(new_session_id)
        self.updateQRImage()

if __name__ == '__main__':
    app = Window1()
    app.mainloop()