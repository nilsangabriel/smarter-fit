# SmarterFit Architecture

## Overview

SmarterFit is an end-to-end smart coaching system designed to aid weightlifters by detecting exercises, evaluating kinematic joint angles in real time, and giving actionable corrective feedback.

```
+-------------------------------------------------------------+
|                      Edge Client (Raspberry Pi)             |
|                                                             |
|   +---------------+     +---------------+     +----------+  |
|   |  qr_app.py    | --> |  recorder.py  | --> |restart.py|  |
|   |  (QR Login)   |     |  (Cam & Timer)|     |  (Done)  |  |
|   +---------------+     +---------------+     +----------+  |
|           ^                     ^                   ^       |
|           |                     |                   |       |
|           +-----------+---------+---------+---------+       |
|                       |                   |                 |
|            +-----------------------+      |                 |
|            |  daemon.py (Flask API)|      v                 |
|            +-----------------------+   Cloudinary           |
|                       |                     |               |
+-----------------------|---------------------|---------------+
                        v                     v
            +------------------------------------+
            |    Central Cloud Backend Server    |
            |     (pd20.onrender.com)            |
            +------------------------------------+
                        |
                        v
+-------------------------------------------------------------+
|               AI Inference Engine (Cloud / GPU)             |
|                                                             |
|   +-------------------+       +-------------------------+   |
|   |   api.py (Flask)  | ----> |  service.py & pipeline  |   |
|   +-------------------+       +-------------------------+   |
|                                    |               |        |
|                                    v               v        |
|                           +-------------+   +-------------+ |
|                           | loader.py   |   |assessment.py| |
|                           | (X3D PyTorch|   | (MediaPipe  | |
|                           |  Classifier)|   |  Kinematics)| |
|                           +-------------+   +-------------+ |
+-------------------------------------------------------------+
```

## Subsystems

### 1. Edge Client (`src/smarter_fit/edge/`)
- Runs locally on the Raspberry Pi connected to a camera and touchscreen display.
- Displays onboarding QR code (`qr_app.py`).
- Captures workout video at ~30 FPS with a 60-second countdown (`recorder.py`).
- Displays celebration screen with animated feedback (`restart.py`).
- Managed by `daemon.py` which interfaces with Cloudinary and notifies the central server.
- Uses file-based IPC in `.runtime/` with robust process management via `psutil`.

### 2. AI Inference Engine (`src/smarter_fit/ai/`)
- Analyzes video clips to classify exercises using a 3D Convolutional Neural Network (X3D).
- Assesses posture according to ISO 11228-3 biomechanical principles:
  - **Barbell Curl**: Starting arm extension (150-180°) and peak flexion (45-70°).
  - **Deadlift**: Flat back angle (160-180°) and shin verticality (70-110°).
  - **Squat**: Knee depth (70-110°), torso angle (>= 145°), knee tracking over toes, and stance width.
  - **Lateral Raises**: Shoulder abduction (80-100°) and elbow straightness (>= 150°).
  - **Overhead Press**: Elbow lockout (160-180°) and vertical overhead arm angle (80-100°).
- Produces annotated video overlay with real-time cues, hints, and measured angles.
