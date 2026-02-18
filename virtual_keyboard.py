import cv2
import mediapipe as mp
from mediapipe import solutions
import numpy as np
import time
from pynput.keyboard import Controller

# Initialize Webcam
cap = cv2.VideoCapture(0)
cap.set(3, 1280)  # Width
cap.set(4, 720)   # Height

# Initialize MediaPipe Hands
mp_hands = solutions.hands
hands = mp_hands.Hands(static_image_mode=False,
                       max_num_hands=2,
                       min_detection_confidence=0.5,
                       min_tracking_confidence=0.5)
mp_draw = solutions.drawing_utils

# Initialize Keyboard Controller
keyboard = Controller()

# Button Class
class Button:
    def __init__(self, pos, text, size=[85, 85]):
        self.pos = pos
        self.size = size
        self.text = text
        
    def draw(self, img, is_pressed=False):
        x, y = self.pos
        w, h = self.size
        
        # Determine color based on state
        if is_pressed:
            bg_color = (0, 255, 0)  # Green when pressed
            text_color = (255, 255, 255)
        else:
            bg_color = (255, 0, 255)  # Purple default
            text_color = (255, 255, 255)
            
        # Draw button background (semi-transparent)
        cv2.rectangle(img, self.pos, (x + w, y + h), bg_color, cv2.FILLED)
        cv2.rectangle(img, self.pos, (x + w, y + h), (50, 50, 50), 3) # Border
        
        # Draw text
        cv2.putText(img, self.text, (x + 20, y + 65),
                    cv2.FONT_HERSHEY_PLAIN, 4, text_color, 4)
        return img

# Define Keyboard Layout
keys = [["Q", "W", "E", "R", "T", "Y", "U", "I", "O", "P"],
        ["A", "S", "D", "F", "G", "H", "J", "K", "L", ";"],
        ["Z", "X", "C", "V", "B", "N", "M", ",", ".", "/"]]

# Create Button Objects using a list comprehension/dictionary logic
button_list = []
# Create a dictionary for fast lookup if needed, though list is fine for drawing
button_dict = {} 

start_x = 50
start_y = 50
gap = 10 

for i, row in enumerate(keys):
    for j, key in enumerate(row):
        # Calculate position for each key
        pos = [start_x + j * (85 + gap), start_y + i * (85 + gap)]
        btn = Button(pos, key)
        button_list.append(btn)
        button_dict[key] = btn

# Cooldown mechanism to prevent multiple types
last_click_time = 0
click_cooldown = 0.5 # seconds

while True:
    success, img = cap.read()
    if not success:
        break
        
    # Flip image for mirroring effect (optional but usually intuitive)
    img = cv2.flip(img, 1)
    
    # Convert to RGB for MediaPipe
    img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    results = hands.process(img_rgb)
    
    # Draw all buttons
    for btn in button_list:
        img = btn.draw(img)
        
    if results.multi_hand_landmarks:
        for hand_landmarks in results.multi_hand_landmarks:
            mp_draw.draw_landmarks(img, hand_landmarks, mp_hands.HAND_CONNECTIONS)
            
            # Get landmarks for index finger tip (8) and middle finger tip (12)
            # We can also use Index (8) and Thumb (4) for pinch
            # Landmarks: 
            # 8: Index Finger Tip
            # 12: Middle Finger Tip
            # 4: Thumb Tip
            
            # Extract coordinates
            h, w, c = img.shape
            
            # Index Finger Tip
            lm8 = hand_landmarks.landmark[8]
            x8, y8 = int(lm8.x * w), int(lm8.y * h)
            
            # Middle Finger Tip (for click gesture reference)
            lm12 = hand_landmarks.landmark[12]
            x12, y12 = int(lm12.x * w), int(lm12.y * h)

            # Check if index finger is over a button
            for btn in button_list:
                bx, by = btn.pos
                bw, bh = btn.size
                
                if bx < x8 < bx + bw and by < y8 < by + bh:
                    # Hover effect
                    cv2.rectangle(img, (bx - 5, by - 5), (bx + bw + 5, by + bh + 5), (175, 0, 175), cv2.FILLED)
                    cv2.putText(img, btn.text, (bx + 20, by + 65), cv2.FONT_HERSHEY_PLAIN, 4, (255, 255, 255), 4)

                    # Calculate distance between index and middle finger
                    # If distance is small, considered a "click"
                    # Distance formula: sqrt((x2-x1)^2 + (y2-y1)^2)
                    length = np.hypot(x8 - x12, y8 - y12)
                    
                    # Threshold for click (adjust based on testing)
                    if length < 50: # Standard threshold for fingers together
                        # Check cooldown
                        current_time = time.time()
                        if current_time - last_click_time > click_cooldown:
                            # Visual feedback for click
                            cv2.rectangle(img, btn.pos, (bx + bw, by + bh), (0, 255, 0), cv2.FILLED)
                            cv2.putText(img, btn.text, (bx + 20, by + 65), cv2.FONT_HERSHEY_PLAIN, 4, (255, 255, 255), 4)
                            
                            # Simulate Key Press
                            keyboard.press(btn.text)
                            keyboard.release(btn.text)
                            
                            last_click_time = current_time
                            
    # Display the output
    cv2.imshow("Virtual Keyboard", img)
    
    # Exit on 'q' key
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break
        
cap.release()
cv2.destroyAllWindows()
