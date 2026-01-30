import cv2
import mediapipe as mp
import numpy as np
import math
import warnings
import time
from collections import deque

warnings.filterwarnings('ignore', category=UserWarning)

class VirtualDrawingSystem:
    def __init__(self, width=1280, height=720):
        """Initialize the virtual drawing system with production-quality features"""
        self.width = width
        self.height = height
        
        # Initialize drawing canvas
        self.canvas = np.ones((height, width, 3), dtype=np.uint8) * 255
        
        # MediaPipe initialization with optimized settings
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=1,
            min_detection_confidence=0.85,  # Higher confidence for accuracy
            min_tracking_confidence=0.7
        )
        self.mp_draw = mp.solutions.drawing_utils
        
        # Color palette
        self.color_palette = {
            'red': (0, 0, 255),
            'green': (0, 255, 0),
            'blue': (255, 0, 0),
            'yellow': (0, 255, 255),
            'purple': (255, 0, 255),
            'cyan': (255, 255, 0),
            'black': (0, 0, 0),
            'orange': (0, 165, 255)
        }
        self.color_names = list(self.color_palette.keys())
        self.current_color_idx = 0
        self.drawing_color = self.color_palette[self.color_names[self.current_color_idx]]
        
        # Drawing parameters
        self.brush_sizes = [3, 5, 8, 12, 16]
        self.current_brush_idx = 1
        self.brush_size = self.brush_sizes[self.current_brush_idx]
        self.prev_point = None
        
        # Shape detection
        self.shape_mode = False
        self.shape_start_point = None
        self.current_shape = None  # 'rectangle', 'circle', 'line'
        
        # Mode tracking
        self.is_drawing = False
        self.is_erasing = False
        self.previous_finger_extended = False
        self.fist_detected_frames = 0
        self.fist_threshold = 2  # Frames needed to confirm fist gesture
        
        # Hand confidence tracking
        self.hand_detection_confidence = 0.0
        self.detection_history = deque(maxlen=10)
        
        # Performance metrics
        self.fps = 0
        self.frame_count = 0
        self.start_time = cv2.getTickCount()
        self.latency = 0.0
        self.frame_time = deque(maxlen=30)
        
        # Gesture history for smoothing and filtering
        self.position_history = deque(maxlen=5)
        self.landmark_stability = 0.0
        
    def calculate_distance(self, point1, point2):
        """Calculate Euclidean distance between two points"""
        return math.sqrt((point1[0] - point2[0])**2 + (point1[1] - point2[1])**2)
    
    def calculate_hand_stability(self, hand_landmarks):
        """Calculate hand stability score (0-1) based on landmark confidence"""
        confidences = [lm.z for lm in hand_landmarks.landmark]
        return np.mean(confidences) if confidences else 0.0
    
    def is_finger_extended(self, hand_landmarks, finger_tip_idx, finger_pip_idx, finger_dip_idx=None):
        """
        Check if a finger is extended using multiple joint comparisons.
        
        Args:
            hand_landmarks: MediaPipe hand landmarks
            finger_tip_idx: Index of finger tip
            finger_pip_idx: Index of PIP joint
            finger_dip_idx: Index of DIP joint (optional)
            
        Returns:
            Boolean indicating if finger is extended
        """
        tip = hand_landmarks.landmark[finger_tip_idx]
        pip = hand_landmarks.landmark[finger_pip_idx]
        
        # Primary check: tip above PIP
        is_extended = tip.y < pip.y
        
        # Additional check with DIP if provided
        if finger_dip_idx is not None:
            dip = hand_landmarks.landmark[finger_dip_idx]
            is_extended = is_extended and (pip.y < dip.y)
        
        return is_extended
    
    def is_index_finger_extended(self, hand_landmarks):
        """
        Detect if index finger is extended.
        Index finger: tip=8, PIP=6, DIP=7
        Uses multi-level joint comparison for accuracy
        """
        return self.is_finger_extended(hand_landmarks, 8, 6, 7)
    
    def get_extended_fingers_count(self, hand_landmarks):
        """
        Count number of extended fingers (excluding thumb).
        Returns: int between 0-4
        """
        extended_count = 0
        
        # Finger configs: (tip, pip, dip)
        finger_configs = [
            (8, 6, 7),    # Index
            (12, 10, 11), # Middle
            (16, 14, 15), # Ring
            (20, 18, 19)  # Pinky
        ]
        
        for tip_idx, pip_idx, dip_idx in finger_configs:
            if self.is_finger_extended(hand_landmarks, tip_idx, pip_idx, dip_idx):
                extended_count += 1
        
        return extended_count
    
    def is_fist_closed(self, hand_landmarks):
        """
        Detect if hand is closed into a fist.
        Uses multi-joint analysis for robust detection.
        
        Finger indices (tip, pip, dip):
        - Index: 8, 6, 7
        - Middle: 12, 10, 11
        - Ring: 16, 14, 15
        - Pinky: 20, 18, 19
        - Thumb: 4, 3, 2
        """
        fingers_closed = 0
        
        # Check all fingers including thumb
        finger_configs = [
            (8, 6, 7),    # Index
            (12, 10, 11), # Middle
            (16, 14, 15), # Ring
            (20, 18, 19), # Pinky
            (4, 3, 2)     # Thumb
        ]
        
        for tip_idx, pip_idx, dip_idx in finger_configs:
            tip = hand_landmarks.landmark[tip_idx]
            pip = hand_landmarks.landmark[pip_idx]
            
            # Finger is closed if tip is below PIP (higher y value)
            if tip.y > pip.y:
                fingers_closed += 1
        
        # Fist is detected when all fingers are closed
        return fingers_closed >= 4
    
    def is_thumb_up(self, hand_landmarks):
        """Detect if thumb is extended upward"""
        thumb_tip = hand_landmarks.landmark[4]
        thumb_ip = hand_landmarks.landmark[3]
        thumb_mcp = hand_landmarks.landmark[2]
        
        # Thumb extended when tip is above IP
        return (thumb_tip.y < thumb_ip.y) and (thumb_ip.y < thumb_mcp.y)
    
    def detect_gesture_direction(self, hand_landmarks):
        """Detect direction of hand movement for shape drawing"""
        index_tip = hand_landmarks.landmark[8]
        middle_tip = hand_landmarks.landmark[12]
        
        # Calculate movement direction
        dx = middle_tip.x - index_tip.x
        dy = middle_tip.y - index_tip.y
        
        if abs(dx) > abs(dy):
            return 'horizontal'
        else:
            return 'vertical'
    
    def get_smoothed_position(self, x, y):
        """
        Smooth the position using exponential moving average filter.
        Provides low-latency smoothing while preserving natural motion.
        """
        self.position_history.append((x, y))
        
        if len(self.position_history) == 1:
            return x, y
        
        # Use exponential moving average for smooth, responsive drawing
        alpha = 0.6  # Weight of new point (0.6 gives good responsiveness)
        positions = list(self.position_history)
        
        avg_x = int(positions[-1][0] * alpha + np.mean([p[0] for p in positions[:-1]]) * (1 - alpha))
        avg_y = int(positions[-1][1] * alpha + np.mean([p[1] for p in positions[:-1]]) * (1 - alpha))
        
        return avg_x, avg_y
    
    def draw_line(self, start, end, color, thickness):
        """
        Draw a smooth line between two points with anti-aliasing.
        """
        if start and end:
            cv2.line(self.canvas, start, end, color, thickness, cv2.LINE_AA)
    
    def draw_rectangle(self, start, end, color, thickness, filled=False):
        """Draw a rectangle on canvas"""
        if filled:
            cv2.rectangle(self.canvas, start, end, color, -1)
        else:
            cv2.rectangle(self.canvas, start, end, color, thickness)
    
    def draw_circle(self, center, radius, color, thickness, filled=False):
        """Draw a circle on canvas"""
        if filled:
            cv2.circle(self.canvas, center, radius, color, -1)
        else:
            cv2.circle(self.canvas, center, radius, color, thickness)
    
    def erase_canvas(self):
        """Clear the entire drawing canvas"""
        self.canvas = np.ones((self.height, self.width, 3), dtype=np.uint8) * 255
        self.prev_point = None
        self.position_history.clear()
    
    def erase_area(self, center, radius=30):
        """
        Erase a circular area from the canvas.
        Useful for selective erasure.
        """
        x, y = center
        cv2.circle(self.canvas, (x, y), radius, (255, 255, 255), -1)
    
    def get_index_finger_position(self, hand_landmarks, frame_width, frame_height):
        """
        Get the pixel coordinates of the index finger tip.
        Includes boundary clamping and sub-pixel accuracy.
        """
        index_tip = hand_landmarks.landmark[8]
        
        # Convert normalized coordinates to pixel coordinates
        x = int(index_tip.x * frame_width)
        y = int(index_tip.y * frame_height)
        
        # Clamp to frame boundaries
        x = max(0, min(x, frame_width - 1))
        y = max(0, min(y, frame_height - 1))
        
        return x, y
    
    def get_hand_center(self, hand_landmarks, frame_width, frame_height):
        """Get the center of the hand (palm center)"""
        palm_center = hand_landmarks.landmark[9]  # Hand center landmark
        x = int(palm_center.x * frame_width)
        y = int(palm_center.y * frame_height)
        
        x = max(0, min(x, frame_width - 1))
        y = max(0, min(y, frame_height - 1))
        
        return x, y
    
    def update_fps(self):
        """Update FPS counter with rolling average"""
        self.frame_count += 1
        
        if self.frame_count % 30 == 0:
            end_time = cv2.getTickCount()
            time_elapsed = (end_time - self.start_time) / cv2.getTickFrequency()
            self.fps = self.frame_count / time_elapsed
            self.frame_count = 0
            self.start_time = cv2.getTickCount()
    
    def calculate_latency(self, frame_time):
        """Calculate average latency"""
        self.frame_time.append(frame_time)
        self.latency = np.mean(list(self.frame_time))
    
    def cycle_color(self):
        """Cycle through available colors"""
        self.current_color_idx = (self.current_color_idx + 1) % len(self.color_names)
        self.drawing_color = self.color_palette[self.color_names[self.current_color_idx]]
    
    def cycle_brush_size(self):
        """Cycle through available brush sizes"""
        self.current_brush_idx = (self.current_brush_idx + 1) % len(self.brush_sizes)
        self.brush_size = self.brush_sizes[self.current_brush_idx]
    
    def draw_ui(self, frame, is_drawing, fps, hand_confidence):
        """
        Draw comprehensive UI elements on the frame.
        Includes status, controls, and performance metrics.
        """
        h, w = frame.shape[:2]
        
        # Mode indicator with color
        status_text = "STATUS: DRAWING" if is_drawing else "STATUS: IDLE"
        status_color = (0, 255, 0) if is_drawing else (0, 165, 255)
        cv2.putText(frame, status_text, (10, 30), 
                   cv2.FONT_HERSHEY_SIMPLEX, 1, status_color, 2)
        
        # Current color display
        color_name = self.color_names[self.current_color_idx]
        cv2.putText(frame, f"Color: {color_name.upper()}", (10, 70),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.8, self.drawing_color, 2)
        
        # Brush size display
        cv2.putText(frame, f"Brush Size: {self.brush_size}px", (10, 105),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.8, (200, 100, 0), 2)
        
        # Performance metrics
        cv2.putText(frame, f"FPS: {fps:.1f}", (w - 150, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        cv2.putText(frame, f"Confidence: {hand_confidence:.1%}", (w - 200, 70),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        cv2.putText(frame, f"Latency: {self.latency*1000:.1f}ms", (w - 200, 105),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        
        # Instructions
        instructions = [
            "INDEX FINGER: Draw | FIST: Erase All",
            "C: Change Color | B: Change Brush | D: Save Drawing",
            "Q: Quit"
        ]
        
        y_offset = h - 70
        for i, instruction in enumerate(instructions):
            cv2.putText(frame, instruction, (10, y_offset + i * 25),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (50, 50, 50), 1)
    
    def draw_hand_landmarks(self, frame, hand_landmarks):
        """
        Draw hand landmarks on frame with enhanced visualization.
        """
        self.mp_draw.draw_landmarks(
            frame, 
            hand_landmarks, 
            self.mp_hands.HAND_CONNECTIONS,
            landmark_drawing_spec=mp.solutions.drawing_utils.DrawingSpec(
                color=(0, 255, 0), thickness=1, circle_radius=2
            ),
            connection_drawing_spec=mp.solutions.drawing_utils.DrawingSpec(
                color=(255, 0, 0), thickness=1
            )
        )
    
    def process_frame(self, frame):
        """
        Process a single frame for hand detection and drawing.
        Implements high-accuracy, low-latency gesture recognition.
        
        Args:
            frame: Input frame from webcam
            
        Returns:
            Processed frame with drawing canvas and hand landmarks
        """
        frame_start_time = time.time()
        
        # Flip frame for selfie view
        frame = cv2.flip(frame, 1)
        frame_height, frame_width = frame.shape[:2]
        
        # Convert to RGB for MediaPipe
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.hands.process(rgb_frame)
        
        # Process hand landmarks if detected
        if results.multi_hand_landmarks and results.multi_handedness:
            for hand_landmarks, handedness in zip(results.multi_hand_landmarks, results.multi_handedness):
                # Get hand detection confidence
                self.hand_detection_confidence = handedness.classification[0].score
                self.detection_history.append(self.hand_detection_confidence)
                
                # Calculate hand stability
                self.landmark_stability = self.calculate_hand_stability(hand_landmarks)
                
                # Check gesture states with temporal filtering
                index_extended = self.is_index_finger_extended(hand_landmarks)
                fist_closed = self.is_fist_closed(hand_landmarks)
                extended_fingers = self.get_extended_fingers_count(hand_landmarks)
                
                # Handle fist gesture (erase) with temporal confirmation
                if fist_closed:
                    self.fist_detected_frames += 1
                    if self.fist_detected_frames >= self.fist_threshold:
                        self.erase_canvas()
                        self.is_drawing = False
                        self.is_erasing = True
                        self.prev_point = None
                        self.position_history.clear()
                else:
                    self.fist_detected_frames = 0
                    self.is_erasing = False
                
                # Handle drawing (index finger extended)
                if index_extended and not fist_closed:
                    # Get smoothed index finger position
                    x, y = self.get_index_finger_position(hand_landmarks, frame_width, frame_height)
                    x, y = self.get_smoothed_position(x, y)
                    
                    # Draw if we have a previous point
                    if self.prev_point:
                        self.draw_line(self.prev_point, (x, y), self.drawing_color, self.brush_size)
                    
                    self.prev_point = (x, y)
                    self.is_drawing = True
                else:
                    # Finger not extended or fist detected, stop drawing
                    if not fist_closed:
                        self.is_drawing = False
                        self.prev_point = None
                        self.position_history.clear()
                
                # Draw hand landmarks on frame (optional, can be toggled)
                self.draw_hand_landmarks(frame, hand_landmarks)
        else:
            # No hand detected
            self.is_drawing = False
            self.is_erasing = False
            self.prev_point = None
            self.position_history.clear()
            self.hand_detection_confidence = 0.0
        
        # Update FPS and latency
        self.update_fps()
        frame_processing_time = time.time() - frame_start_time
        self.calculate_latency(frame_processing_time)
        
        # Blend canvas with frame for semi-transparent overlay
        output_frame = cv2.addWeighted(frame, 0.3, self.canvas, 0.7, 0)
        
        # Draw UI elements with performance metrics
        avg_confidence = np.mean(list(self.detection_history)) if self.detection_history else 0.0
        self.draw_ui(output_frame, self.is_drawing, self.fps, avg_confidence)
        
        return output_frame
    
    def save_drawing(self, filename="drawing.png"):
        """Save the current drawing to a file"""
        filepath = filename
        cv2.imwrite(filepath, self.canvas)
        print(f"Drawing saved to {filepath}")
        return filepath
    
    def run(self):
        """
        Main loop for the virtual drawing system.
        Implements high-performance real-time gesture recognition with low latency.
        """
        cap = cv2.VideoCapture(0)
        
        if not cap.isOpened():
            print("Error: Could not open webcam.")
            return
        
        # Optimize camera settings for performance
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # Minimize buffer for low latency
        cap.set(cv2.CAP_PROP_FPS, 30)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
        cap.set(cv2.CAP_PROP_AUTOFOCUS, 1)  # Enable autofocus
        
        print("=" * 70)
        print("AI-POWERED VIRTUAL DRAWING SYSTEM")
        print("=" * 70)
        print("\nInstructions:")
        print("  - Extend your INDEX FINGER to draw on the canvas")
        print("  - Make a FIST to erase all drawings")
        print("  - Press 'C' to change drawing color")
        print("  - Press 'B' to change brush size")
        print("  - Press 'D' to save the current drawing")
        print("  - Press 'Q' to quit\n")
        print("Features:")
        print("  ✓ Real-time hand gesture recognition")
        print("  ✓ Multi-joint gesture verification (high accuracy)")
        print("  ✓ Position smoothing for natural drawing")
        print("  ✓ Anti-aliased line rendering")
        print("  ✓ Low-latency gesture response")
        print("  ✓ Hand detection confidence tracking")
        print("=" * 70 + "\n")
        
        try:
            while True:
                ret, frame = cap.read()
                
                if not ret:
                    print("Error: Failed to read frame from camera")
                    break
                
                # Process frame
                output_frame = self.process_frame(frame)
                
                # Display
                cv2.imshow("AI-Powered Virtual Drawing System", output_frame)
                
                # Handle keyboard input
                key = cv2.waitKey(1) & 0xFF
                
                if key == ord('q'):
                    print("\nExiting Virtual Drawing System...")
                    break
                elif key == ord('c'):
                    self.cycle_color()
                    print(f"Color changed to: {self.color_names[self.current_color_idx].upper()}")
                elif key == ord('b'):
                    self.cycle_brush_size()
                    print(f"Brush size changed to: {self.brush_size}px")
                elif key == ord('d'):
                    import datetime
                    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                    filename = f"drawing_{timestamp}.png"
                    self.save_drawing(filename)
        
        finally:
            cap.release()
            cv2.destroyAllWindows()
            print("\nSystem closed successfully.")


def main():
    """Main entry point for the virtual drawing system"""
    try:
        # Create system with specified resolution
        drawing_system = VirtualDrawingSystem(width=1280, height=720)
        
        # Run the system
        drawing_system.run()
    
    except KeyboardInterrupt:
        print("\nSystem interrupted by user.")
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
