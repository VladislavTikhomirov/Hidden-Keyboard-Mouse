import cv2
import mediapipe as mp
from mediapipe import solutions
import numpy as np
import time
from pynput.keyboard import Controller, Key

# Initialize Webcam
cap = cv2.VideoCapture(0)
cap.set(3, 1280)
cap.set(4, 720)

# Initialize MediaPipe Hands
mp_hands = solutions.hands
hands = mp_hands.Hands(
    static_image_mode=False,
    max_num_hands=2,
    model_complexity=1,
    min_detection_confidence=0.5,
    min_tracking_confidence=0.5
)
mp_draw = solutions.drawing_utils
keyboard = Controller()

class Button:
    def __init__(self, pos, text, size=[85, 85]):
        self.pos = pos
        self.size = size
        self.text = text
        
    def draw(self, img, is_hovered=False):
        x, y = self.pos
        w, h = self.size
        
        color = (175, 0, 175) if is_hovered else (255, 0, 255)
        
        # Draw button
        cv2.rectangle(img, self.pos, (x + w, y + h), color, cv2.FILLED)
        cv2.rectangle(img, self.pos, (x + w, y + h), (50, 50, 50), 3)
        
        # Adjust text size for longer strings like "Space"
        font_scale = 2 if len(self.text) > 1 else 4
        cv2.putText(img, self.text, (x + 15, y + 65),
                    cv2.FONT_HERSHEY_PLAIN, font_scale, (255, 255, 255), 4)
        return img

# --- Keyboard Layout Configuration ---
keys = [["Q", "W", "E", "R", "T", "Y", "U", "I", "O", "P"],
        ["A", "S", "D", "F", "G", "H", "J", "K", "L", ";"],
        ["Z", "X", "C", "V", "B", "N", "M", ",", ".", "/"]]

button_list = []
start_x, start_y = 50, 50
gap = 10

# Regular Keys
for i, row in enumerate(keys):
    for j, key in enumerate(row):
        button_list.append(Button([start_x + j * (85 + gap), start_y + i * (85 + gap)], key))

# Special Keys (Row 4)
# Caps Lock (Width 150), Space (Width 400), Delete (Width 150)
button_list.append(Button([start_x, start_y + 3 * (85 + gap)], "Caps", [150, 85]))
button_list.append(Button([start_x + 160 + gap, start_y + 3 * (85 + gap)], "Space", [450, 85]))
button_list.append(Button([start_x + 610 + 2*gap, start_y + 3 * (85 + gap)], "Del", [150, 85]))

is_caps = False
last_click_time = 0
click_cooldown = 0.5



while True:
    success, img = cap.read()
    if not success: break
    img = cv2.flip(img, 1)
    img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    results = hands.process(img_rgb)
    
    # Draw logic
    for btn in button_list:
        img = btn.draw(img)
        
    if results.multi_hand_landmarks:
        for hand_landmarks in results.multi_hand_landmarks:
            mp_draw.draw_landmarks(img, hand_landmarks, mp_hands.HAND_CONNECTIONS)
            
            h, w, _ = img.shape
            x8, y8 = int(hand_landmarks.landmark[8].x * w), int(hand_landmarks.landmark[8].y * h)
            x12, y12 = int(hand_landmarks.landmark[12].x * w), int(hand_landmarks.landmark[12].y * h)

            for btn in button_list:
                bx, by = btn.pos
                bw, bh = btn.size
                
                if bx < x8 < bx + bw and by < y8 < by + bh:
                    img = btn.draw(img, is_hovered=True)
                    length = np.hypot(x8 - x12, y8 - y12)
                    
                    if length < 40:
                        current_time = time.time()
                        if current_time - last_click_time > click_cooldown:
                            # Visual Feedback
                            cv2.rectangle(img, btn.pos, (bx + bw, by + bh), (0, 255, 0), cv2.FILLED)
                            
                            # Execute Key Press Logic
                            if btn.text == "Space":
                                keyboard.press(" ")
                                keyboard.release(" ")
                            elif btn.text == "Del":
                                keyboard.press(Key.backspace)
                                keyboard.release(Key.backspace)
                            elif btn.text == "Caps":
                                is_caps = not is_caps
                            else:
                                char = btn.text if is_caps else btn.text.lower()
                                keyboard.press(char)
                                keyboard.release(char)
                            
                            last_click_time = current_time
                            
    # Status Indicator for Caps Lock
    status = "CAPS ON" if is_caps else "caps off"
    cv2.putText(img, status, (1000, 50), cv2.FONT_HERSHEY_PLAIN, 2, (0, 255, 0), 2)

    cv2.imshow("Virtual Keyboard", img)
    if cv2.waitKey(1) & 0xFF == ord('q'): break
        
cap.release()
cv2.destroyAllWindows()