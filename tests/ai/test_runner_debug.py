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
        
        # Initialize person detection with default parameters
        self.person_detector = PersonDetectionModule()
        
        # Create output directory for saved frames
        self.output_dir = "output_frames"
        os.makedirs(self.output_dir, exist_ok=True)
        
        # Counter for saved images
        self.image_counter = 0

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
    
    def preprocess_frame(self, frame):
        """Apply preprocessing to improve detection in difficult poses"""
        # Convert to BGR for processing if not already
        frame_bgr = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR) if len(frame.shape) == 3 and frame.shape[2] == 3 else frame
        
        # Apply slight Gaussian blur to reduce noise
        blurred = cv2.GaussianBlur(frame_bgr, (3, 3), 0)
        
        # Enhance contrast
        lab = cv2.cvtColor(blurred, cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab)
        clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
        cl = clahe.apply(l)
        enhanced_lab = cv2.merge((cl, a, b))
        enhanced = cv2.cvtColor(enhanced_lab, cv2.COLOR_LAB2BGR)
        
        return enhanced

    def save_prediction_frame(self, original_frame, annotated_frame, predicted_action):
        """Save both original and annotated frames when a prediction is made"""
        # Convert both frames to BGR for saving with cv2
        original_bgr = cv2.cvtColor(original_frame, cv2.COLOR_RGB2BGR)
        annotated_bgr = cv2.cvtColor(annotated_frame, cv2.COLOR_RGB2BGR)
        
        # Create filenames with timestamp and prediction
        base_filename = f"{predicted_action}_{self.image_counter}"
        original_path = os.path.join(self.output_dir, f"{base_filename}_original.jpg")
        annotated_path = os.path.join(self.output_dir, f"{base_filename}_annotated.jpg")
        
        # Save images
        cv2.imwrite(original_path, original_bgr)
        cv2.imwrite(annotated_path, annotated_bgr)
        
        # Increment counter
        self.image_counter += 1
        
        print(f"Saved prediction frames: {base_filename}")

    def save_debug_frame(self, frame, status):
        """Save frames for debugging detection issues"""
        debug_dir = os.path.join(self.output_dir, "debug")
        os.makedirs(debug_dir, exist_ok=True)
        
        # Convert frame to BGR for saving with cv2
        frame_bgr = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR) if len(frame.shape) == 3 and frame.shape[2] == 3 else frame
        
        # Create debug filename
        debug_path = os.path.join(debug_dir, f"debug_{status}_{random.randint(1000, 9999)}.jpg")
        
        # Save image
        cv2.imwrite(debug_path, frame_bgr)
        
        print(f"Saved debug frame: {debug_path}")

    def process_video(self, input_video_path):
        reader = imageio.get_reader(input_video_path)
        meta_data = reader.get_meta_data()
        fps = meta_data['fps']
        
        # Get the first frame to determine dimensions
        sample_frame = reader.get_data(0)
        original_height, original_width = sample_frame.shape[:2]
        
        # Define high resolution
        target_height = 1280
        target_width = 720
        
        pred_arr = []
        segment_frames = []
        segment_landmarks = []
        segment_detection_status = []
        segment_bboxes = []
        segment_ready_status = []
        
        segment_duration_sec = 4.0
        segment_frame_count = int(segment_duration_sec * fps)
        current_frame = 0
        frame_count = 0
        detection_failures = 0
        
        print("Starting video processing...")

        for frame in reader:
            frame_count += 1
            
            # High-res frame for saving
            high_res_frame = cv2.resize(frame, (target_width, target_height))
            
            # Preprocess frame to improve detection
            process_frame = self.preprocess_frame(frame)
            
            # Try detecting with preprocessed frame
            person_detected, bbox, pose_landmarks = self.person_detector.detect_person(process_frame)
            ready_for_prediction = person_detected and self.person_detector.is_ready_for_prediction()
            
            # Debug: Save occasional frames when detection fails
            if not person_detected and frame_count % 30 == 0:
                self.save_debug_frame(process_frame, "detection_failed")
                detection_failures += 1
                print(f"Detection failed on frame {frame_count}")
            
            segment_frames.append(high_res_frame)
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
                
                # Print segment stats for debugging
                print(f"Segment {current_frame // segment_frame_count}: "
                      f"Detection rate: {person_detected_count}/{segment_frame_count} "
                      f"({person_detected_count/segment_frame_count:.1%})")
                
                # Only predict if both person detected and ready for prediction
                if person_detected_majority and ready_for_prediction_majority:
                    start_sec = (current_frame - len(segment_frames)) / fps
                    end_sec = start_sec + segment_duration_sec

                    # Predict action based on the current segment
                    predicted_action = self.pred_module.predict(input_video_path, start_sec, end_sec)
                    pred_arr.append(predicted_action)  # Append predictions

                    # Find the best frame in the segment (one with landmarks)
                    best_idx = None
                    for i in range(len(segment_frames)):
                        if segment_landmarks[i]:
                            best_idx = i
                            break
                    
                    # If no frame with landmarks found, use middle frame
                    if best_idx is None:
                        best_idx = len(segment_frames) // 2
                    
                    rep_frame = segment_frames[best_idx]
                    
                    # Perform posture assessment if person was detected in this frame
                    if segment_detection_status[best_idx]:
                        feedback = self.posture_assessor.get_landmarks(cv2.cvtColor(rep_frame, cv2.COLOR_RGB2BGR), predicted_action)
                    else:
                        feedback = ["No person detected", "N/A", "N/A"]
                    
                    # Create annotated frame
                    frm_bgr = cv2.cvtColor(rep_frame, cv2.COLOR_RGB2BGR)
                    
                    if segment_detection_status[best_idx] and segment_landmarks[best_idx]:
                        frm_bgr = self.draw_landmarks(frm_bgr, segment_landmarks[best_idx])
                    
                    # Add text annotations with larger font size for high-res
                    detection_status = "Person Detected" if segment_detection_status[best_idx] else "No Person Detected"
                    
                    # Adjust font size and thickness for 1080p
                    font_size = 1.0
                    thickness = 2
                    
                    cv2.putText(frm_bgr, f"Status: {detection_status}", (60, 60),
                                cv2.FONT_HERSHEY_SIMPLEX, font_size, 
                                (0, 255, 0) if segment_detection_status[best_idx] else (0, 0, 255),
                                thickness, cv2.LINE_AA)
                    
                    if segment_detection_status[best_idx]:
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
                    
                    # Save both original and annotated frames
                    self.save_prediction_frame(rep_frame, annotated_frame, predicted_action)
                    
                elif person_detected_majority and not ready_for_prediction_majority:
                    predicted_action = "Preparing"
                    # Save a debug frame
                    mid_idx = len(segment_frames) // 2
                    debug_frame = segment_frames[mid_idx]
                    self.save_debug_frame(debug_frame, "preparing")
                    
                else:
                    predicted_action = "No Action"
                    # Save a debug frame
                    mid_idx = len(segment_frames) // 2
                    debug_frame = segment_frames[mid_idx]
                    self.save_debug_frame(debug_frame, "no_action")
                
                # Reset for next segment
                segment_frames = []
                segment_detection_status = []
                segment_bboxes = []
                segment_landmarks = []
                segment_ready_status = []

        reader.close()
        self.person_detector.close()
        self.file_name = pred_arr
        
        print(f"Video processing complete. Processed {frame_count} frames.")
        print(f"Detection failures: {detection_failures}")
    
    def renameFile(self, arr):
        # If no predictions were made (no person detected in any segment) return this
        if not arr:
            return "no_person_detected"
        return max(set(arr), key=arr.count)

    def run(self):
        latest_video_file = self.input_dir  # For direct file input
        #latest_video_file = self.get_latest_video()  # Uncomment for directory search
        print(f"Processing video: {latest_video_file}")

        self.process_video(latest_video_file)
        most_predicted = self.renameFile(self.file_name)
        
        print(f"Processing complete. Most predicted action: {most_predicted}")
        print(f"Total frames saved: {self.image_counter * 2}")  # *2 because we save original and annotated
        
        if self.image_counter == 0:
            print("No predictions were made, so no prediction images were saved.")
            print("Check the debug frames in the output_frames/debug directory.")
        else:
            print(f"Images saved in directory: {self.output_dir}")