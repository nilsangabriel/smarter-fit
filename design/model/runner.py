import os
import glob
import cv2
import imageio
import random
import mediapipe as mp
from modelLoader import PredictionModule
from assessment import PostureAssessment
from detectPerson import PersonDetectionModule 

random.seed()

class SmartFit:
    def __init__(self, input_dir):
        self.input_dir = input_dir
        self.file_name = list()
        
        # Initialize MediaPipe pose detection for drawing
        self.mp_pose = mp.solutions.pose
        self.mp_drawing = mp.solutions.drawing_utils
        self.mp_drawing_styles = mp.solutions.drawing_styles
        
        # Initialize class modules
        self.pred_module = PredictionModule()
        self.posture_assessor = PostureAssessment()
        self.person_detector = PersonDetectionModule()

    def get_latest_video(self):
        # Search for all .mp4 files in the directory
        video_files = glob.glob(os.path.join(self.input_dir, "*.mp4"))
        if not video_files:
            raise FileNotFoundError("No videos found")
        latest_video = max(video_files, key=os.path.getmtime)
        return latest_video

    def draw_landmarks(self, image, pose_landmarks):
        if pose_landmarks:
            self.mp_drawing.draw_landmarks(
                image,
                pose_landmarks,
                self.mp_pose.POSE_CONNECTIONS,
                landmark_drawing_spec=self.mp_drawing.DrawingSpec(color=(255, 255, 255), thickness=2, circle_radius=1),
                connection_drawing_spec=self.mp_drawing.DrawingSpec(color=(255, 255, 255), thickness=2))
                
        return image

    def process_video(self, input_video_path, output_video_path):
        reader = imageio.get_reader(input_video_path)
        meta_data = reader.get_meta_data()
        fps = meta_data['fps']
        output_fps = min(22, fps)
        
        # Get the first frame to determine dimensions
        sample_frame = reader.get_data(0)
        original_height, original_width = sample_frame.shape[:2]
        
        # Define 1080p resolution
        target_height = 1080
        #target_width = 1920 # Tip: Never do this, gg sa pc mo tas panget rin naman output
        target_width = int(original_width * (target_height / original_height))
        
        # Create writer with specific resolution
        writer = imageio.get_writer(output_video_path, fps=output_fps, 
                                macro_block_size=None,
                                quality=9)  # Higher quality (0-10)

        pred_arr = []
        segment_frames = []
        segment_landmarks = []
        segment_detection_status = []
        segment_bboxes = []
        segment_ready_status = []
        
        segment_duration_sec = 4.0
        segment_frame_count = int(segment_duration_sec * fps)
        current_frame = 0
        skipped_segments = 0

        for frame in reader:
            # Store original frame for processing (MediaPipe works better on original size)
            process_frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
            
            high_res_frame = cv2.resize(frame, (target_width, target_height))
            
            # Detect on the process_frame (original size)
            person_detected, bbox, pose_landmarks = self.person_detector.detect_person(process_frame)
            ready_for_prediction = person_detected and self.person_detector.is_ready_for_prediction()
            
            segment_frames.append(high_res_frame) # Store 1080p frames
            segment_detection_status.append(person_detected)
            segment_bboxes.append(bbox)
            segment_landmarks.append(pose_landmarks)
            segment_ready_status.append(ready_for_prediction)
            
            current_frame += 1

            if len(segment_frames) == segment_frame_count:
                # Check if person was detected in majority of frames in this segment
                person_detected_count = sum(segment_detection_status)
                person_detected_majority = person_detected_count > (segment_frame_count / 2)
                
                # Check if ready for prediction in majority of frames in this segment
                ready_for_prediction_count = sum(segment_ready_status)
                ready_for_prediction_majority = ready_for_prediction_count > (segment_frame_count / 2)
                
                # Only predict if both person detected and ready for prediction
                if person_detected_majority and ready_for_prediction_majority:
                    start_sec = (current_frame - len(segment_frames)) / fps
                    end_sec = start_sec + segment_duration_sec

                    # Predict action based on the current segment
                    predicted_action = self.pred_module.predict(input_video_path, start_sec, end_sec)
                    pred_arr.append(predicted_action)  # Append predictions

                    # Use the middle frame for posture assessment
                    mid_idx = len(segment_frames) // 2
                    rep_frame = segment_frames[mid_idx]
                    
                    # Only perform posture assessment if person was detected in this frame
                    if segment_detection_status[mid_idx]:
                        feedback = self.posture_assessor.get_landmarks(cv2.cvtColor(rep_frame, cv2.COLOR_RGB2BGR), predicted_action)
                    else:
                        feedback = ["No person detected", "N/A", "N/A"]
                elif person_detected_majority and not ready_for_prediction_majority:
                    predicted_action = "Preparing"
                    feedback = ["Please stabilize your position", "Keep feet still", "N/A"]
                    skipped_segments += 1
                else:
                    predicted_action = "No Action"
                    feedback = ["No person detected", "N/A", "N/A"]
                    skipped_segments += 1
                
                # Annotations on each frame
                for i, frm in enumerate(segment_frames):
                    frm_bgr = cv2.cvtColor(frm, cv2.COLOR_RGB2BGR)

                    if segment_detection_status[i]:
                        # Scale landmarks to high-res if needed
                        if segment_landmarks[i]:
                            # Draw the landmarks on high-res frame
                            frm_bgr = self.draw_landmarks(frm_bgr, segment_landmarks[i])
                    
                    # Add text annotations with larger font size for high-res
                    detection_status = "Person Detected" if segment_detection_status[i] else "No Person Detected"
                    
                    # Adjust font size and thickness for 1080p
                    font_size = 1.0  # Increased from 0.5
                    thickness = 2    # Increased from 1
                    
                    cv2.putText(frm_bgr, f"Status: {detection_status}", (60, 60),
                                cv2.FONT_HERSHEY_SIMPLEX, font_size, 
                                (0, 255, 0) if segment_detection_status[i] else (0, 0, 255),
                                thickness, cv2.LINE_AA)
                    
                    if segment_detection_status[i]:
                        frm_bgr = self.person_detector.draw_foot_stability_status(frm_bgr)
                    
                    cv2.putText(frm_bgr, f"Action: {predicted_action}", (60, 100),
                                cv2.FONT_HERSHEY_SIMPLEX, font_size, (0, 255, 0), thickness, cv2.LINE_AA)
                    
                    cv2.putText(frm_bgr, f"Feedback: {feedback[0]}", (60, 140),
                                cv2.FONT_HERSHEY_SIMPLEX, font_size, (0, 0, 255), thickness, cv2.LINE_AA)
                    
                    cv2.putText(frm_bgr, f"Hint: {feedback[1]}", (60, 180),
                                cv2.FONT_HERSHEY_SIMPLEX, font_size, (0, 0, 255), thickness, cv2.LINE_AA)
                    
                    cv2.putText(frm_bgr, f"Angle: {feedback[2]}", (60, 220),
                                cv2.FONT_HERSHEY_SIMPLEX, font_size, (0, 0, 255), thickness, cv2.LINE_AA)
                    
                    annotated_frame = cv2.cvtColor(frm_bgr, cv2.COLOR_BGR2RGB)
                    writer.append_data(annotated_frame)
                
                # Reset for next segment
                segment_frames = []
                segment_detection_status = []
                segment_bboxes = []
                segment_landmarks = []
                segment_ready_status = []

        writer.close()
        reader.close()
        
        self.person_detector.close()
        self.file_name = pred_arr
    
    def renameFile(self, arr):
        # If no predictions were made (no person detected in any segment) return this
        if not arr:
            return "no_person_detected"
        return max(set(arr), key=arr.count)

    def run(self):
        latest_video_file = self.input_dir  # For direct file input
        #latest_video_file = self.get_latest_video()  # Uncomment for directory search
        #print(f"Latest video found: {latest_video_file}")

        video_filename = os.path.basename(latest_video_file)
        
        temp_output_video_path = f"temp_file_{video_filename}"
        
        self.process_video(latest_video_file, temp_output_video_path)
        most_predicted = self.renameFile(self.file_name)
        new_output_video_path = f"{most_predicted}_{random.randint(10000,99999)}.mp4"

        os.rename(temp_output_video_path, new_output_video_path)
        print(f"Processed video saved to: {new_output_video_path}")
        
        # For a much more cleaner removal, para walang error like "directory not found" ganun
        if os.path.exists(temp_output_video_path):
            os.remove(temp_output_video_path)  # Remove temp after checking