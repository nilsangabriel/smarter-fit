# AI Pipeline & Biomechanical Kinematics

## Pipeline Flow

1. **Intake**: Video loaded frame-by-frame via `imageio`.
2. **Person & Stability Detection**: MediaPipe Pose model detects person bounding box and tracks foot stability over a 15-frame window.
3. **Action Classification**: Encoded 4-second video segments are subsampled, normalized, and classified using PyTorchVideo X3D Kinetics model.
4. **Posture Assessment**: Middle representative frame is analyzed for joint angles based on ISO 11228-3 ergonomics guidelines.
5. **Annotation**: Landmarks, action labels, guidance hints, and measured angles are overlaid on 1080p output video.

## Supported Exercises & Angle Rules

| Exercise | Primary Joint Check | Target Range | Evaluated Metric |
| :--- | :--- | :--- | :--- |
| **BarbellCurl** | Left Elbow Angle | 150°-180° (Bottom), 45°-70° (Top) | Full ROM arm bend |
| **Deadlift** | Hip-Spine Angle & Shin Angle | 160°-180° (Back), 70°-110° (Shin) | Straight back & foot balance |
| **Squat** | Knee Angle & Back Angle | 70°-110° (Knee), >=145° (Back) | Squat depth, torso uprightness, knee alignment |
| **LateralRaises**| Arm-Torso Angle & Elbow Angle | 80°-100° (Torso), >=150° (Elbow) | Shoulder elevation & arm straightness |
| **OverheadPress**| Elbow Angle & Arm-Torso Angle | 160°-180° (Elbow), 80°-100° (Arm) | Full overhead lockout & verticality |
