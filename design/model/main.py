from runner import SmartFit

class Video_loader:
    def __init__(self, video_path):
        self.video_path = video_path  # Store video path
        self.smartfit = SmartFit(input_dir=video_path)  # Initialize SmartFit
    
    def process_video(self):
        return self.smartfit.run()  # Process video and return the output path
