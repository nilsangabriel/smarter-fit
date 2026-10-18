import os
import glob
import cv2
import imageio
import random
import mediapipe as mp
try:
    from smarter_fit.ai.assessment import PostureAssessment
    from smarter_fit.ai.detector import PersonDetectionModule
    from smarter_fit.ai.loader import PredictionModule
except ImportError:
    from assessment import PostureAssessment
    from detectPerson import PersonDetectionModule
    from modelLoader import PredictionModule

random.seed()

class SmartFit:
    def __init__(self, input_dir, save_frames=False, frames_output_dir=None):
        self.input_dir = input_dir
        self.file_name = list()
        self.save_frames = save_frames  # Flag to enable/disable frame saving
        
        # Set default frames output directory if not provided
        if save_frames and frames_output_dir is None:
            self.frames_output_dir = "saved_frames"
        else:
            self.frames_output_dir = frames_output_dir
            
        # Create output directories if they don't exist
        if self.save_frames:
            os.makedirs(os.path.join(self.frames_output_dir, "raw"), exist_ok=True)
            os.makedirs(os.path.join(self.frames_output_dir, "annotated"), exist_ok=True)
        
        # Initialize MediaPipe pose detection for drawing
        self.mp_pose = mp.solutions.pose
        self.mp_drawing = mp.solutions.drawing_utils
        self.mp_drawing_styles = mp.solutions.drawing_styles
        
        # Initialize the person detection module
        self.person_detector = PersonDetectionModule()

    def get_latest_video(self):
        # Search for all .mp4 files in the directory
        video_files = glob.glob(os.path.join(self.input_dir, "*.mp4"))
        if not video_files:
            raise FileNotFoundError("No videos found")
        latest_video = max(video_files, key=os.path.getmtime)
        return latest_video

    def save_frame_image(self, raw_frame, annotated_frame, frame_index, segment_index):
        """Save both raw and annotated frames as images"""
        if not self.save_frames:
            return
            
        # Save raw frame (RGB to BGR for OpenCV saving)
        raw_path = os.path.join(self.frames_output_dir, "raw", f"segment_{segment_index}_frame_{frame_index}.jpg")
        cv2.imwrite(raw_path, cv2.cvtColor(raw_frame, cv2.COLOR_RGB2BGR))
        
        # Save annotated frame (already in BGR format)
        annotated_path = os.path.join(self.frames_output_dir, "annotated", f"segment_{segment_index}_frame_{frame_index}.jpg")
        cv2.imwrite(annotated_path, annotated_frame)

    def draw_landmarks(self, image, pose_landmarks):
        """Draw pose landmarks on the image if available - all in white color"""
        if pose_landmarks:
            # Create custom drawing specs with white color
            white_landmark_spec = self.mp_drawing.DrawingSpec(
                color=(255, 255, 255),  # White color for points
                thickness=2,
                circle_radius=4  # Slightly larger radius for better visibility
            )
            
            white_connection_spec = self.mp_drawing.DrawingSpec(
                color=(255, 255, 255),  # White color for connections
                thickness=2
            )
            
            # Draw the pose landmarks on the image with white color
            self.mp_drawing.draw_landmarks(
                image,
                pose_landmarks,
                self.mp_pose.POSE_CONNECTIONS,
                landmark_drawing_spec=white_landmark_spec,
                connection_drawing_spec=white_connection_spec
            )
                
        return image

    def process_video(self, input_video_path, output_video_path):
        reader = imageio.get_reader(input_video_path)
        meta_data = reader.get_meta_data()
        fps = meta_data['fps']
        output_fps = min(22, fps)
        writer = imageio.get_writer(output_video_path, fps=output_fps)

        # Initialize class modules
        pred_module = PredictionModule()
        posture_assessor = PostureAssessment()

        pred_arr = []
        segment_frames = []
        segment_landmarks = []  # Store landmarks for each frame in segment
        segment_detection_status = []  # Store detection status for each frame
        segment_bboxes = []  # Store bounding boxes for each frame
        segment_ready_status = []  # Store ready for prediction status for each frame
        
        segment_duration_sec = 4.0  # Duration for each clip
        segment_frame_count = int(segment_duration_sec * fps)
        current_frame = 0
        skipped_segments = 0
        segment_count = 0

        # Process video frame-by-frame using imageio
        for frame in reader:
            # Convert to BGR for OpenCV processing
            frame_bgr = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
            
            # Detect person in the frame
            person_detected, bbox, pose_landmarks = self.person_detector.detect_person(frame_bgr)
            
            # Check if ready for prediction (feet are stable)
            ready_for_prediction = person_detected and self.person_detector.is_ready_for_prediction()
            
            # Store original frame, detection status, bbox, landmarks, and ready status
            segment_frames.append(frame)
            segment_detection_status.append(person_detected)
            segment_bboxes.append(bbox)
            segment_landmarks.append(pose_landmarks)
            segment_ready_status.append(ready_for_prediction)
            
            current_frame += 1

            if len(segment_frames) == segment_frame_count:
                segment_count += 1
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
                    predicted_action = pred_module.predict(input_video_path, start_sec, end_sec)
                    pred_arr.append(predicted_action)  # Append predictions

                    # Use the middle frame for posture assessment
                    mid_idx = len(segment_frames) // 2
                    rep_frame = segment_frames[mid_idx]
                    
                    # Only perform posture assessment if person was detected in this frame
                    if segment_detection_status[mid_idx]:
                        feedback = posture_assessor.get_landmarks(rep_frame, predicted_action)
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
                
                # Annotations on each frames
                for i, frm in enumerate(segment_frames):
                    # Keep original frame for saving raw image
                    original_frame = frm.copy()
                    
                    # Convert to BGR for OpenCV processing
                    frm_bgr = cv2.cvtColor(frm, cv2.COLOR_RGB2BGR)

                    if segment_detection_status[i]:
                        #frm_bgr = self.person_detector.draw_bounding_box(frm_bgr, segment_bboxes[i]) # Box
                        frm_bgr = self.draw_landmarks(frm_bgr, segment_landmarks[i]) # Draw WHITE landmarks
                    
                    # Add text annotations
                    detection_status = "Person Detected" if segment_detection_status[i] else "No Person Detected"
                    cv2.putText(frm_bgr, f"Status: {detection_status}", (30, 30),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.45, 
                                (0, 255, 0) if segment_detection_status[i] else (0, 0, 255),
                                1, cv2.LINE_AA)
                    
                    # Add ready status indicator
                    if segment_detection_status[i]:
                        frm_bgr = self.person_detector.draw_foot_stability_status(frm_bgr)
                    
                    cv2.putText(frm_bgr, f"Action: {predicted_action}", (30, 50),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 0), 1, cv2.LINE_AA)
                    
                    cv2.putText(frm_bgr, f"Feedback: {feedback[0]}", (30, 70),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 255), 1, cv2.LINE_AA)
                    
                    cv2.putText(frm_bgr, f"Hint: {feedback[1]}", (30, 90),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 255), 1, cv2.LINE_AA)
                    
                    cv2.putText(frm_bgr, f"Angle: {feedback[2]}", (30, 120),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 255), 1, cv2.LINE_AA)
                    
                    # Save raw and annotated frames if enabled
                    if self.save_frames:
                        self.save_frame_image(original_frame, frm_bgr, i, segment_count)
                    
                    annotated_frame = cv2.cvtColor(frm_bgr, cv2.COLOR_BGR2RGB)
                    writer.append_data(annotated_frame)
                
                # Reset for next segment
                segment_frames = []
                segment_detection_status = []
                segment_bboxes = []
                segment_landmarks = []
                segment_ready_status = []

        # Process any remaining frames
        if segment_frames:
            segment_count += 1
            person_detected_count = sum(segment_detection_status)
            person_detected_majority = person_detected_count > (len(segment_frames) / 2)
            
            ready_for_prediction_count = sum(segment_ready_status)
            ready_for_prediction_majority = ready_for_prediction_count > (len(segment_frames) / 2)
            
            if person_detected_majority and ready_for_prediction_majority:
                start_sec = (current_frame - len(segment_frames)) / fps
                end_sec = current_frame / fps
                
                predicted_action = pred_module.predict(input_video_path, start_sec, end_sec)
                pred_arr.append(predicted_action)
                
                mid_idx = len(segment_frames) // 2
                rep_frame = segment_frames[mid_idx]
                
                if segment_detection_status[mid_idx]:
                    feedback = posture_assessor.get_landmarks(rep_frame, predicted_action)
                else:
                    feedback = ["No person detected", "N/A", "N/A"]
            elif person_detected_majority:
                predicted_action = "Preparing"
                feedback = ["Please stabilize your position", "Keep feet still", "N/A"]
            else:
                predicted_action = "No Action"
                feedback = ["No person detected", "N/A", "N/A"]
            
            for i, frm in enumerate(segment_frames):
                # Keep original frame for saving raw image
                original_frame = frm.copy()
                
                # Convert to BGR for OpenCV processing
                frm_bgr = cv2.cvtColor(frm, cv2.COLOR_RGB2BGR)

                if segment_detection_status[i]:
                    frm_bgr = self.draw_landmarks(frm_bgr, segment_landmarks[i])
                
                detection_status = "Person Detected" if segment_detection_status[i] else "No Person Detected"
                cv2.putText(frm_bgr, f"Status: {detection_status}", (30, 30),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, 
                            (0, 255, 0) if segment_detection_status[i] else (0, 0, 255),
                            1, cv2.LINE_AA)
                
                if segment_detection_status[i]:
                    frm_bgr = self.person_detector.draw_foot_stability_status(frm_bgr)
                
                cv2.putText(frm_bgr, f"Action: {predicted_action}", (30, 50),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1, cv2.LINE_AA)
                
                cv2.putText(frm_bgr, f"Feedback: {feedback[0]}", (30, 70),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1, cv2.LINE_AA)
                
                cv2.putText(frm_bgr, f"Hint: {feedback[1]}", (30, 90),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1, cv2.LINE_AA)
                
                cv2.putText(frm_bgr, f"Angle: {feedback[2]}", (30, 120),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1, cv2.LINE_AA)
                
                # Save raw and annotated frames if enabled
                if self.save_frames:
                    self.save_frame_image(original_frame, frm_bgr, i, segment_count)
                
                annotated_frame = cv2.cvtColor(frm_bgr, cv2.COLOR_BGR2RGB)
                writer.append_data(annotated_frame)

        writer.close()
        reader.close()
        
        self.person_detector.close()
        self.file_name = pred_arr
    
    def renameFile(self, arr):
        # If no predictions were made (no person detected in any segment)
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
            
        # Report if frames were saved
        if self.save_frames:
            print(f"Frame images saved to {self.frames_output_dir}")

        return new_output_video_path