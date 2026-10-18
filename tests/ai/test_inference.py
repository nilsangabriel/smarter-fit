"""Manual and integration test script for SmartFit video inference pipeline."""

import argparse
import os
import sys

try:
    from smarter_fit.ai.pipeline import SmartFit
except ImportError:
    from pipeline import SmartFit


def run_test(video_path: str):
    """Run SmartFit pipeline on specified video file."""
    if not os.path.exists(video_path):
        print(f"Test video not found at: {video_path}")
        print("Set SMARTERFIT_TEST_VIDEO or pass path via argument to execute inference test.")
        return

    smartfit = SmartFit(input_dir=video_path)
    output_path = smartfit.run()
    print(f"Inference test completed successfully. Output: {output_path}")


def main():
    parser = argparse.ArgumentParser(description="Test SmartFit action recognition & posture evaluation.")
    parser.add_argument("video_path", nargs="?", default=os.getenv("SMARTERFIT_TEST_VIDEO", "sample_test.avi"))
    args = parser.parse_args()

    run_test(args.video_path)


if __name__ == "__main__":
    main()
