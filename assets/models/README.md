# SmarterFit Model Checkpoints

This directory stores trained deep learning model checkpoints for exercise action recognition.

## Expected Checkpoint

- **Filename**: `model-v1.ckpt`
- **Architecture**: PyTorchVideo X3D Kinetics (Fine-tuned on gym exercises)
- **Classes**:
  1. `BarbellCurl`
  2. `Deadlift`
  3. `LateralRaises`
  4. `OverheadPress`
  5. `Squat`

## Usage

Place your trained `model-v1.ckpt` file in this directory:
```bash
cp /path/to/your/checkpoint.ckpt assets/models/model-v1.ckpt
```

Or configure a custom location via environment variable:
```bash
export SMARTERFIT_MODEL_PATH="/path/to/custom/checkpoint.ckpt"
```
