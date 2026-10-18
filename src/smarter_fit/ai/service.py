"""Video loading and processing coordination service."""

try:
    from smarter_fit.ai.pipeline import SmartFit
except ImportError:
    from pipeline import SmartFit


class Video_loader:
    """Wrapper coordinating video intake and execution via SmartFit."""

    def __init__(self, video_path: str):
        self.video_path = video_path
        self.smartfit = SmartFit(input_dir=video_path)

    def process_video(self) -> str:
        """Process video through posture assessment and action recognition."""
        return self.smartfit.run()
