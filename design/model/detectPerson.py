import cv2
import numpy as np
import mediapipe as mp
import time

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
        
        # Foot landmarks in MediaPipe Pose (ankle, heel, foot_index for both left and right)
        self.foot_landmarks = [
            self.mp_pose.PoseLandmark.LEFT_ANKLE,
            self.mp_pose.PoseLandmark.LEFT_HEEL,
            self.mp_pose.PoseLandmark.LEFT_FOOT_INDEX,
            self.mp_pose.PoseLandmark.RIGHT_ANKLE,
            self.mp_pose.PoseLandmark.RIGHT_HEEL,
            self.mp_pose.PoseLandmark.RIGHT_FOOT_INDEX
        ]
        
        # Store previous foot positions for movement detection
        self.prev_foot_positions = None
        
        # Foot stability parameters
        self.foot_history = []  # Store foot positions over time
        self.max_history_frames = 15  # Number of frames to keep for stability check
        self.movement_threshold = 30.0  # Maximum allowed movement in pixels to consider feet stable
        self.stable_frames_required = 10  # Number of stable frames required before starting prediction
        
        # State tracking
        self.is_feet_stable = False
        self.stable_frame_count = 0
        self.last_detection_time = 0
        
    def detect_person(self, frame):
        # Convert to RGB for MediaPipe processing
        image_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.pose.process(image_rgb)
        
        # If no pose landmarks detected, return early
        if not results.pose_landmarks:
            # Reset stability tracking when person is not detected
            self.is_feet_stable = False
            self.stable_frame_count = 0
            self.prev_foot_positions = None
            self.foot_history = []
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
            # Reset stability tracking when landmarks aren't visible enough
            self.is_feet_stable = False
            self.stable_frame_count = 0
            self.prev_foot_positions = None
            self.foot_history = []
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
        
        # Check foot stability
        self.check_foot_stability(results.pose_landmarks, w, h)
        
        return True, bounding_box, results.pose_landmarks
    
    def check_foot_stability(self, pose_landmarks, frame_width, frame_height):
        """Check if feet are stable (not moving) over multiple frames"""
        # Extract foot positions
        current_foot_positions = []
        
        for landmark_id in self.foot_landmarks:
            landmark = pose_landmarks.landmark[landmark_id]
            if landmark.visibility > self.detection_threshold:
                x = int(landmark.x * frame_width)
                y = int(landmark.y * frame_height)
                current_foot_positions.append((x, y))
        
        # If we don't have enough visible foot landmarks, reset stability tracking
        if len(current_foot_positions) < 4:  # Need at least 4 foot landmarks to be visible
            self.is_feet_stable = False
            self.stable_frame_count = 0
            self.foot_history = []
            return False
        
        # Add current positions to history
        self.foot_history.append(current_foot_positions)
        
        # Keep only the last N frames
        if len(self.foot_history) > self.max_history_frames:
            self.foot_history.pop(0)
        
        # Need enough history to determine stability
        if len(self.foot_history) < 5:
            return False
        
        # Check for movement across frames in history
        is_current_frame_stable = True
        
        # Compare the most recent frame with earlier frames
        latest_positions = self.foot_history[-1]
        
        # Check against the first frame in our history window
        reference_positions = self.foot_history[0]
        
        if len(latest_positions) == len(reference_positions):
            for i in range(len(latest_positions)):
                x1, y1 = latest_positions[i]
                x2, y2 = reference_positions[i]
                distance = np.sqrt((x2 - x1)**2 + (y2 - y1)**2)
                
                if distance > self.movement_threshold:
                    is_current_frame_stable = False
                    break
        else:
            is_current_frame_stable = False
        
        # Update stability counters
        if is_current_frame_stable:
            self.stable_frame_count += 1
        else:
            self.stable_frame_count = 0
        
        # Update overall stability state
        self.is_feet_stable = (self.stable_frame_count >= self.stable_frames_required)
        
        return self.is_feet_stable
    
    def is_ready_for_prediction(self):
        """Determine if the system is ready to start predicting exercises"""
        return self.is_feet_stable
    
    def draw_bounding_box(self, frame, bbox):
        if bbox:
            x, y, w, h = bbox
            cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
            cv2.putText(frame, "Person Detected", (x, y - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
        return frame
    
    def draw_foot_stability_status(self, frame):
        """Display foot stability status on frame"""
        status_text = "Feet Stable: Ready for Exercise" if self.is_feet_stable else "Adjusting Position..."
        color = (0, 255, 0) if self.is_feet_stable else (0, 165, 255)  # Green if stable, orange if not
        
        cv2.putText(frame, status_text, (30, 150), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1, cv2.LINE_AA)
        
        # Display stability counter
        if not self.is_feet_stable:
            progress = f"Stability: {self.stable_frame_count}/{self.stable_frames_required}"
            cv2.putText(frame, progress, (30, 170),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1, cv2.LINE_AA)
        
        return frame
    
    def close(self):
        self.pose.close()