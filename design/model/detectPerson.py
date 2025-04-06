import cv2
import numpy as np
import mediapipe as mp

class PersonDetectionModule:
    def __init__(self):
        # Initialize MediaPipe pose detection
        self.mp_pose = mp.solutions.pose
        self.pose = self.mp_pose.Pose(
            static_image_mode=False,
            model_complexity=1,
            enable_segmentation=False,
            min_detection_confidence=0.5)
        
        # Threshold for minimum confidence to consider a detection valid
        self.detection_threshold = 0.5
        
    def detect_person(self, frame):
        # Convert to RGB for MediaPipe processing
        image_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.pose.process(image_rgb)
        
        # If no pose landmarks detected, return early
        if not results.pose_landmarks:
            return False, None, None
        
        # Get image dimensions
        h, w, _ = frame.shape
        
        # Extract all landmark positions
        landmarks = []
        for landmark in results.pose_landmarks.landmark:
            # Convert normalized coordinates to pixel coordinates
            x, y = int(landmark.x * w), int(landmark.y * h)
            # Store visibility with coordinates
            landmarks.append((x, y, landmark.visibility))
        
        # Filter landmarks with good visibility
        visible_landmarks = [lm for lm in landmarks if lm[2] > self.detection_threshold]
        
        if not visible_landmarks:
            return False, None, None
        
        # Calculate bounding box from visible landmarks
        x_coords = [lm[0] for lm in visible_landmarks]
        y_coords = [lm[1] for lm in visible_landmarks]
        
        # Get bounding box coordinates
        x_min, y_min = min(x_coords), min(y_coords)
        x_max, y_max = max(x_coords), max(y_coords)
        
        # Add some padding to the bounding box
        padding = 20
        x_min = max(0, x_min - padding)
        y_min = max(0, y_min - padding)
        x_max = min(w, x_max + padding)
        y_max = min(h, y_max + padding)
        
        # Calculate width and height of bounding box
        bbox_width = x_max - x_min
        bbox_height = y_max - y_min
        
        # Create bounding box tuple (x, y, width, height)
        bounding_box = (x_min, y_min, bbox_width, bbox_height)
        
        return True, bounding_box, results.pose_landmarks
    
    def draw_bounding_box(self, frame, bbox):
        if bbox:
            x, y, w, h = bbox
            cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
            cv2.putText(frame, "Person Detected", (x, y - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
        return frame
    
    def close(self):
        self.pose.close()