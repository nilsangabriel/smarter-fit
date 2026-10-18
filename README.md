<p align="center">
  <a href="" rel="noopener">
 <img src="https://i.imgur.com/AZ2iWek.png" alt="Project logo"></a>
</p>
<h3 align="center">SmarterFit</h3>

<div align="center">

  [![Status](https://img.shields.io/badge/status-active-success.svg)]() 
  [![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE.md)
  [![Python](https://img.shields.io/badge/python-3.9+-blue.svg)]()

</div>

---

<p align="center"> A smart coach that aids your weight lifting exercise by correcting form mistakes using computer vision and deep learning.
    <br> 
</p>

## 📝 Table of Contents
- [About the Project](#about)
- [Directory Structure](#structure)
- [Technology Stack](#tech_stack)
- [Getting Started](#getting_started)
- [Usage & Running](#usage)
- [Documentation](#documentation)
- [License](#license)

## 💡 About the Project <a name = "about"></a>
**SmarterFit** combines edge computing and deep learning to deliver real-time, automated feedback for resistance training. It tracks exercise execution, classifies movement types, evaluates biomechanical postures against ISO standards, and highlights form corrections on video recordings.

Key capabilities:
- **Action Recognition**: Uses PyTorchVideo X3D Kinetics deep neural networks to identify exercises (`BarbellCurl`, `Deadlift`, `LateralRaises`, `OverheadPress`, `Squat`).
- **Biomechanical Kinematics**: Computes joint angles using MediaPipe Pose to provide instant hints (e.g., knee alignment, back angle, arm extension).
- **Edge Kiosk Application**: A lightweight Raspberry Pi client featuring session QR onboarding, workout countdown timers, webcam capture, and Cloudinary video sync.

## 📂 Directory Structure <a name = "structure"></a>
```text
smarter-fit/
├── src/
│   └── smarter_fit/
│       ├── ai/                  # AI & Computer Vision inference engine
│       │   ├── api.py           # Flask inference server (/predict)
│       │   ├── assessment.py    # Joint angle kinematics & posture rules
│       │   ├── detector.py      # MediaPipe person & foot stability tracking
│       │   ├── loader.py        # PyTorch Lightning X3D model architecture
│       │   ├── pipeline.py      # Video processing pipeline (SmartFit)
│       │   └── service.py       # Inference coordinator
│       └── edge/                # Raspberry Pi edge client & kiosk UI
│           ├── config.py        # Centralized path & environment config
│           ├── daemon.py        # Edge supervisor Flask API & process manager
│           ├── qr_app.py        # Kiosk QR code onboarding screen
│           ├── recorder.py      # Webcam recording & workout countdown
│           └── restart.py       # Post-workout completion screen
├── assets/                      # Media and model artifacts
│   ├── images/cat.gif           # UI animations
│   └── models/README.md         # Checkpoints instructions
├── docs/                        # Architecture & deployment runbooks
│   ├── ai_pipeline.md
│   ├── architecture.md
│   └── edge_deployment.md
├── notebooks/                   # Model training & exploration
│   └── TrainDesign.ipynb
├── scripts/                     # Developer & dataset utilities
│   └── rename_dataset.py
├── tests/                       # Automated unit & integration tests
│   ├── ai/
│   ├── edge/
│   └── fixtures/
├── pyproject.toml               # Python packaging metadata
└── requirements.txt             # Project dependencies
```

## ⛏️ Technology Stack <a name = "tech_stack"></a>
- **Deep Learning**: PyTorch, PyTorch Lightning, PyTorchVideo (X3D)
- **Computer Vision**: OpenCV, MediaPipe, Pillow, ImageIO
- **Edge UI & Hardware**: Tkinter, Python 3.12, Raspberry Pi
- **Cloud & Networking**: Flask, Cloudinary, Requests, Python-Dotenv

## 🏁 Getting Started <a name = "getting_started"></a>

### Prerequisites
- Python 3.9+ (Python 3.10-3.12 recommended)
- Webcam (or video files for testing)
- CUDA-compatible GPU (optional, CPU supported)

### Installation
```bash
# Clone the repository
git clone https://github.com/nilsangabriel/smarter-fit.git
cd smarter-fit

# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install core and AI dependencies
pip install -r requirements.txt
pip install -e .
```

### Environment Configuration
Copy `.env.example` to `.env` and fill in your Cloudinary and API endpoints:
```bash
cp .env.example .env
```

## 🎈 Usage <a name = "usage"></a>

### Running the Raspberry Pi Edge Kiosk
```bash
python -m smarter_fit.edge.daemon
# Or run individual UI components:
python -m smarter_fit.edge.qr_app
python -m smarter_fit.edge.recorder User
python -m smarter_fit.edge.restart
```

### Running the AI Inference Server
```bash
python -m smarter_fit.ai.api
```
Send an inference request:
```bash
curl -X POST http://localhost:5000/predict \
  -H "Content-Type: application/json" \
  -d '{"video_path": "path/to/workout.mp4"}'
```

### Running Tests
```bash
pytest
```

## 📚 Documentation <a name = "documentation"></a>
- [System Architecture](docs/architecture.md)
- [AI Pipeline & Kinematics Specification](docs/ai_pipeline.md)
- [Edge Deployment on Raspberry Pi](docs/edge_deployment.md)

## 📄 License <a name = "license"></a>
This project is licensed under the MIT License - see the LICENSE file for details.
