import cv2
import mediapipe as mp
import numpy as np
import os

class Posture:
    def __init__(self):
        self.mp_pose = mp.solutions.pose
        self.pose = self.mp_pose.Pose(min_detection_confidence=0.5, min_tracking_confidence=0.5)
        self.mp_drawing = mp.solutions.drawing_utils

    def calculate_angle(self, a, b, c):
        a = np.array(a)  # First point
        b = np.array(b)  # Middle point
        c = np.array(c)  # Last point

        radians = np.arctan2(c[1] - b[1], c[0] - b[0]) - np.arctan2(a[1] - b[1], a[0] - b[0])
        angle = np.abs(radians * 180.0 / np.pi)

        if angle > 180.0:
            angle = 360.0 - angle

        return angle
    
    def assess_barbell_curl(self, landmarks):
        left_elbow_angle = self.calculate_angle(
            [landmarks[self.mp_pose.PoseLandmark.LEFT_SHOULDER.value].x, landmarks[self.mp_pose.PoseLandmark.LEFT_SHOULDER.value].y],
            [landmarks[self.mp_pose.PoseLandmark.LEFT_ELBOW.value].x, landmarks[self.mp_pose.PoseLandmark.LEFT_ELBOW.value].y],
            [landmarks[self.mp_pose.PoseLandmark.LEFT_WRIST.value].x, landmarks[self.mp_pose.PoseLandmark.LEFT_WRIST.value].y],
        )
        
        # Check if in bottom position (extended arms)
        if 150 <= left_elbow_angle <= 180:
            return ["Good starting position!",
                    "Arms nicely extended",
                    round(left_elbow_angle, 2)]
        # Check if in top position (flexed arms)
        elif 45 <= left_elbow_angle <= 70:
            return ["Great curl at the top!",
                    "Perfect arm bend",
                    round(left_elbow_angle, 2)]
        else:
            return ["Adjust your arm bend",
                    "Bottom: arms straight (150-180°) | Top: arms bent (45-70°)",
                    round(left_elbow_angle, 2)]

    def assess_deadlift(self, landmarks):
        # Back angle check
        back_angle = self.calculate_angle(
            [landmarks[self.mp_pose.PoseLandmark.LEFT_SHOULDER.value].x, landmarks[self.mp_pose.PoseLandmark.LEFT_SHOULDER.value].y],
            [landmarks[self.mp_pose.PoseLandmark.LEFT_HIP.value].x, landmarks[self.mp_pose.PoseLandmark.LEFT_HIP.value].y],
            [landmarks[self.mp_pose.PoseLandmark.LEFT_KNEE.value].x, landmarks[self.mp_pose.PoseLandmark.LEFT_KNEE.value].y],
        )
        
        # Shin angle check
        shin_angle = self.calculate_angle(
            [landmarks[self.mp_pose.PoseLandmark.LEFT_ANKLE.value].x, landmarks[self.mp_pose.PoseLandmark.LEFT_ANKLE.value].y],
            [landmarks[self.mp_pose.PoseLandmark.LEFT_KNEE.value].x, landmarks[self.mp_pose.PoseLandmark.LEFT_KNEE.value].y],
            [landmarks[self.mp_pose.PoseLandmark.LEFT_HIP.value].x, landmarks[self.mp_pose.PoseLandmark.LEFT_HIP.value].y],
        )
        
        if 160 <= back_angle <= 180 and 70 <= shin_angle <= 110:
            return ["Perfect deadlift form!",
                    "Back flat and weight centered",
                    round(back_angle, 2)]
        elif back_angle < 160:
            return ["Straighten your back",
                    "Look forward and chest up, straight back (160-180°)",
                    round(back_angle, 2)]
        else:
            return ["Adjust your shin position",
                    "Check weight balance on feet",
                    round(shin_angle, 2)]

    def assess_squat(self, landmarks):
        # Knee angle (depth)
        knee_angle = self.calculate_angle(
            [landmarks[self.mp_pose.PoseLandmark.LEFT_HIP.value].x, landmarks[self.mp_pose.PoseLandmark.LEFT_HIP.value].y],
            [landmarks[self.mp_pose.PoseLandmark.LEFT_KNEE.value].x, landmarks[self.mp_pose.PoseLandmark.LEFT_KNEE.value].y],
            [landmarks[self.mp_pose.PoseLandmark.LEFT_ANKLE.value].x, landmarks[self.mp_pose.PoseLandmark.LEFT_ANKLE.value].y],
        )
        
        # Back angle
        back_angle = self.calculate_angle(
            [landmarks[self.mp_pose.PoseLandmark.LEFT_SHOULDER.value].x, landmarks[self.mp_pose.PoseLandmark.LEFT_SHOULDER.value].y],
            [landmarks[self.mp_pose.PoseLandmark.LEFT_HIP.value].x, landmarks[self.mp_pose.PoseLandmark.LEFT_HIP.value].y],
            [landmarks[self.mp_pose.PoseLandmark.LEFT_KNEE.value].x, landmarks[self.mp_pose.PoseLandmark.LEFT_KNEE.value].y],
        )
        
        # Knee alignment - checking if knees are tracking correctly over toes
        # Get left side points in 2D space (x is left-right, y is up-down)
        left_hip = [landmarks[self.mp_pose.PoseLandmark.LEFT_HIP.value].x, landmarks[self.mp_pose.PoseLandmark.LEFT_HIP.value].y]
        left_knee = [landmarks[self.mp_pose.PoseLandmark.LEFT_KNEE.value].x, landmarks[self.mp_pose.PoseLandmark.LEFT_KNEE.value].y]
        left_ankle = [landmarks[self.mp_pose.PoseLandmark.LEFT_ANKLE.value].x, landmarks[self.mp_pose.PoseLandmark.LEFT_ANKLE.value].y]
        left_foot_index = [landmarks[self.mp_pose.PoseLandmark.LEFT_FOOT_INDEX.value].x, landmarks[self.mp_pose.PoseLandmark.LEFT_FOOT_INDEX.value].y]
        
        # Get right side points
        right_hip = [landmarks[self.mp_pose.PoseLandmark.RIGHT_HIP.value].x, landmarks[self.mp_pose.PoseLandmark.RIGHT_HIP.value].y]
        right_knee = [landmarks[self.mp_pose.PoseLandmark.RIGHT_KNEE.value].x, landmarks[self.mp_pose.PoseLandmark.RIGHT_KNEE.value].y]
        right_ankle = [landmarks[self.mp_pose.PoseLandmark.RIGHT_ANKLE.value].x, landmarks[self.mp_pose.PoseLandmark.RIGHT_ANKLE.value].y]
        right_foot_index = [landmarks[self.mp_pose.PoseLandmark.RIGHT_FOOT_INDEX.value].x, landmarks[self.mp_pose.PoseLandmark.RIGHT_FOOT_INDEX.value].y]
        
        # Calculate knee tracking alignment (knees should align with toes)
        # Check if knee is tracking over foot (x-coordinates should be similar)
        left_knee_alignment = abs(left_knee[0] - left_foot_index[0])
        right_knee_alignment = abs(right_knee[0] - right_foot_index[0])
        
        # Calculate stance width (distance between ankles)
        stance_width = abs(left_ankle[0] - right_ankle[0])
        
        # Acceptable threshold for knee alignment (knees should be close to being over toes)
        alignment_threshold = 0.05  # Adjust based on testing
        
        # Acceptable stance width (not too wide or narrow)
        min_stance = 0.1  # Minimum distance between feet
        max_stance = 0.35  # Maximum distance between feet
        
        # Bottom of squat with good depth
        if 70 <= knee_angle <= 110 and back_angle >= 145:
            # Check knee alignment and stance width
            if left_knee_alignment > alignment_threshold or right_knee_alignment > alignment_threshold:
                return ["Watch your knee alignment",
                        "Keep knees tracking over toes, not sideways",
                        round(max(left_knee_alignment, right_knee_alignment), 2)]
            elif stance_width < min_stance:
                return ["Feet too close together",
                        "Take a slightly wider stance for stability",
                        round(stance_width, 2)]
            elif stance_width > max_stance:
                return ["Stance too wide",
                        "Bring feet closer for better form",
                        round(stance_width, 2)]
            else:
                return ["Great squat depth!",
                        "Good knee alignment and stance width",
                        round(knee_angle, 2)]
        # Top of squat (standing)
        elif knee_angle > 160:
            return ["Standing tall",
                    "Ready for your next squat",
                    round(knee_angle, 2)]
        # Poor back position
        elif back_angle < 145:
            return ["Keep your chest up",
                    "No arched back",
                    round(back_angle, 2)]
        # Needs more depth
        else:
            # Still check knee alignment even when not at full depth
            if left_knee_alignment > alignment_threshold or right_knee_alignment > alignment_threshold:
                return ["Knees moving sideways",
                        "Keep knees aligned with toes",
                        round(max(left_knee_alignment, right_knee_alignment), 2)]
            else:
                return ["Try to squat a bit deeper",
                        "While keeping your form solid at 70-110°",
                        round(knee_angle, 2)]

    def assess_lateral_raises(self, landmarks):
        # Arm to torso angle
        shoulder_angle = self.calculate_angle(
            [landmarks[self.mp_pose.PoseLandmark.LEFT_HIP.value].x, landmarks[self.mp_pose.PoseLandmark.LEFT_HIP.value].y],
            [landmarks[self.mp_pose.PoseLandmark.LEFT_SHOULDER.value].x, landmarks[self.mp_pose.PoseLandmark.LEFT_SHOULDER.value].y],
            [landmarks[self.mp_pose.PoseLandmark.LEFT_ELBOW.value].x, landmarks[self.mp_pose.PoseLandmark.LEFT_ELBOW.value].y],
        )
        
        # Elbow straightness
        elbow_angle = self.calculate_angle(
            [landmarks[self.mp_pose.PoseLandmark.LEFT_SHOULDER.value].x, landmarks[self.mp_pose.PoseLandmark.LEFT_SHOULDER.value].y],
            [landmarks[self.mp_pose.PoseLandmark.LEFT_ELBOW.value].x, landmarks[self.mp_pose.PoseLandmark.LEFT_ELBOW.value].y],
            [landmarks[self.mp_pose.PoseLandmark.LEFT_WRIST.value].x, landmarks[self.mp_pose.PoseLandmark.LEFT_WRIST.value].y],
        )
        
        # Arms raised to shoulder height
        if 80 <= shoulder_angle <= 100 and elbow_angle >= 150:
            return ["Perfect arm height!",
                    "Arms straight at shoulder level",
                    round(shoulder_angle, 2)]
        # Arms down position
        elif shoulder_angle <= 30:
            return ["Arms in start position",
                    "Ready to raise",
                    round(shoulder_angle, 2)]
        elif elbow_angle < 150:
            return ["Keep your arms straighter",
                    "Don't bend at the elbows",
                    round(elbow_angle, 2)]
        else:
            return ["Adjust your arm height",
                    "Aim for shoulder level, parallel to floor (90°)",
                    round(shoulder_angle, 2)]

    def assess_overhead_press(self, landmarks):
        elbow_angle = self.calculate_angle(
            [landmarks[self.mp_pose.PoseLandmark.LEFT_WRIST.value].x, landmarks[self.mp_pose.PoseLandmark.LEFT_WRIST.value].y],
            [landmarks[self.mp_pose.PoseLandmark.LEFT_ELBOW.value].x, landmarks[self.mp_pose.PoseLandmark.LEFT_ELBOW.value].y],
            [landmarks[self.mp_pose.PoseLandmark.LEFT_SHOULDER.value].x, landmarks[self.mp_pose.PoseLandmark.LEFT_SHOULDER.value].y],
        )
        
        arm_torso_angle = self.calculate_angle(
            [landmarks[self.mp_pose.PoseLandmark.LEFT_HIP.value].x, landmarks[self.mp_pose.PoseLandmark.LEFT_HIP.value].y],
            [landmarks[self.mp_pose.PoseLandmark.LEFT_SHOULDER.value].x, landmarks[self.mp_pose.PoseLandmark.LEFT_SHOULDER.value].y],
            [landmarks[self.mp_pose.PoseLandmark.LEFT_ELBOW.value].x, landmarks[self.mp_pose.PoseLandmark.LEFT_ELBOW.value].y],
        )
        
        # Arms fully extended overhead
        if 160 <= elbow_angle <= 180:
            if 80 <= arm_torso_angle <= 100:
                return ["Arms fully extended!",
                        "Great overhead position",
                        round(elbow_angle, 2)]
            else:
                return ["Center your arms overhead",
                        "Keep them straight up",
                        round(arm_torso_angle, 2)]
        # Bottom position
        elif 70 <= elbow_angle <= 110:
            return ["Good starting position",
                    "Ready to press up",
                    round(elbow_angle, 2)]
        else:
            return ["Watch your arm position",
                    "Bottom: arms bent (70-110°) | Top: arms straight (160-180°)",
                    round(elbow_angle, 2)]

class PostureAssessment(Posture):
    def __init__(self):
        super().__init__()
        self.feedback = ""

    def get_landmarks(self, image, exercise):
        results = self.pose.process(image)
        
        # Check if pose landmarks were detected
        if not results.pose_landmarks:
            return ["Whole body not detected", "Make sure your whole body is visible", "N/A"]
        
        landmarks = results.pose_landmarks.landmark
                
        if exercise == "BarbellCurl":
            self.feedback = self.assess_barbell_curl(landmarks)
        elif exercise == "Deadlift":
            self.feedback = self.assess_deadlift(landmarks)
        elif exercise == "Squat":
            self.feedback = self.assess_squat(landmarks)
        elif exercise == "LateralRaises":
            self.feedback = self.assess_lateral_raises(landmarks)
        elif exercise == "OverheadPress":
            self.feedback = self.assess_overhead_press(landmarks)
        else:
            self.feedback = ["Exercise not recognized", "Try one of the supported exercises", "N/A"]
        
        return self.feedback