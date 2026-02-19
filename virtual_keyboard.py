import cv2
import mediapipe as mp
import numpy as np
import time
from pynput.keyboard import Controller, Key

# --- CONFIGURATION ---
FLIP_LAYOUT_VERTICALLY = True  # <--- SET TO TRUE to swap Top/Bottom rows
KEY_COLOR_DEFAULT = (255, 0, 255)
KEY_COLOR_HOVER = (0, 255, 255)
KEY_COLOR_PRESS = (0, 255, 0)
BORDER_COLOR = (50, 50, 50)

# --- Keyboard Layout ---
keys_layout = [
    ["Q", "W", "E", "R", "T", "Y", "U", "I", "O", "P"],
    ["A", "S", "D", "F", "G", "H", "J", "K", "L", ";"],
    ["Z", "X", "C", "V", "B", "N", "M", ",", ".", "/"]
]

# --- Setup ---
cap = cv2.VideoCapture(0)
cap.set(3, 1280)
cap.set(4, 720)

mp_hands = mp.solutions.hands
hands = mp_hands.Hands(
    static_image_mode=False,
    max_num_hands=2,
    model_complexity=1,
    min_detection_confidence=0.5,
    min_tracking_confidence=0.5
)
mp_draw = mp.solutions.drawing_utils
keyboard = Controller()

# --- Globals ---
corners = []
buttons = []
calibrated = False
last_click_time = 0
CLICK_COOLDOWN = 0.4

# --- Helper Functions ---

def interpolate(p1, p2, t):
    """Linear interpolation between p1 and p2"""
    return (int(p1[0] + (p2[0] - p1[0]) * t), 
            int(p1[1] + (p2[1] - p1[1]) * t))

class Button:
    def __init__(self, pts, text):
        self.pts = np.array(pts, np.int32)
        self.text = text
        M = cv2.moments(self.pts)
        if M["m00"] != 0:
            self.cx = int(M["m10"] / M["m00"])
            self.cy = int(M["m01"] / M["m00"])
        else:
            self.cx, self.cy = 0, 0

    def draw(self, img, state="default"):
        if state == "press":
            color = KEY_COLOR_PRESS
            thick = -1
        elif state == "hover":
            color = KEY_COLOR_HOVER
            thick = 2
        else:
            color = KEY_COLOR_DEFAULT
            thick = 2
            
        cv2.polylines(img, [self.pts], True, color, 2)
        if state == "press":
            cv2.fillPoly(img, [self.pts], color)
            
        # Draw Text (Centered)
        scale = 1.5 if len(self.text) > 1 else 2.5
        cv2.putText(img, self.text, (self.cx - 15, self.cy + 10),
                    cv2.FONT_HERSHEY_PLAIN, scale, (255, 255, 255), 2)

    def is_inside(self, x, y):
        return cv2.pointPolygonTest(self.pts, (x, y), False) >= 0

def generate_buttons(corner_pts):
    btns = []
    tl, tr, br, bl = corner_pts
    total_rows = 4 # 3 rows letters + 1 row spacebar
    
    # --- 1. LETTER KEYS ---
    for r, row_keys in enumerate(keys_layout):
        cols = len(row_keys)
        for c, char in enumerate(row_keys):
            u1 = c / cols
            u2 = (c + 1) / cols
            
            # Vertical Logic (Flipped vs Normal)
            if FLIP_LAYOUT_VERTICALLY:
                # Map row 0 (Q) to the BOTTOM (v close to 1.0)
                # Map row 2 (Z) to the MIDDLE
                # We need to invert the row index for V calculation
                # Row 0 -> should be at slot 3 (0.75 to 1.0)??
                # Wait, standard physical keyboard:
                # [Space] is near user. [QWERTY] is far.
                # If FLIP = True, we assume Bottom of Screen = FAR, Top = NEAR?
                # The user asked to reflect over X axis.
                
                # Let's map strict inversion:
                # Normal: Row 0 is at Top (0.0-0.25)
                # Flipped: Row 0 is at Bottom (0.75-1.0)
                inv_r = (total_rows - 1) - r 
                v1 = inv_r / total_rows
                v2 = (inv_r + 1) / total_rows
            else:
                # Standard
                v1 = r / total_rows
                v2 = (r + 1) / total_rows

            # Interpolation
            top_s = interpolate(tl, tr, u1)
            top_e = interpolate(tl, tr, u2)
            bot_s = interpolate(bl, br, u1)
            bot_e = interpolate(bl, br, u2)
            
            k_tl = interpolate(top_s, bot_s, v1)
            k_tr = interpolate(top_e, bot_e, v1)
            k_br = interpolate(top_e, bot_e, v2)
            k_bl = interpolate(top_s, bot_s, v2)
            
            btns.append(Button([k_tl, k_tr, k_br, k_bl], char))
            
    # --- 2. SPECIAL KEYS (Space, Del, Enter) ---
    # These are logically "Row 3". 
    # Normal: v 0.75 - 1.0 (Bottom)
    # Flipped: v 0.0 - 0.25 (Top)
    
    if FLIP_LAYOUT_VERTICALLY:
        row_v1 = 0.0
        row_v2 = 0.25
    else:
        row_v1 = 0.75
        row_v2 = 1.0
        
    specials = [
        {"text": "Space", "u_start": 0.0, "u_end": 0.6},
        {"text": "Del",   "u_start": 0.6, "u_end": 0.8},
        {"text": "Ent",   "u_start": 0.8, "u_end": 1.0}
    ]
    
    for s in specials:
        u1, u2 = s["u_start"], s["u_end"]
        
        top_s = interpolate(tl, tr, u1)
        top_e = interpolate(tl, tr, u2)
        bot_s = interpolate(bl, br, u1)
        bot_e = interpolate(bl, br, u2)
        
        k_tl = interpolate(top_s, bot_s, row_v1)
        k_tr = interpolate(top_e, bot_e, row_v1)
        k_br = interpolate(top_e, bot_e, row_v2)
        k_bl = interpolate(top_s, bot_s, row_v2)
        
        btns.append(Button([k_tl, k_tr, k_br, k_bl], s["text"]))

    return btns

def mouse_handler(event, x, y, flags, param):
    global corners, calibrated, buttons
    if event == cv2.EVENT_LBUTTONDOWN and not calibrated:
        if len(corners) < 4:
            corners.append((x, y))
        if len(corners) == 4:
            buttons = generate_buttons(corners)
            calibrated = True

cv2.namedWindow("Inverted Keyboard")
cv2.setMouseCallback("Inverted Keyboard", mouse_handler)

# --- Main Loop ---
while True:
    success, img = cap.read()
    if not success: break
    
    # Draw Calibration Guides
    if not calibrated:
        cv2.putText(img, "Click 4 Corners (TL->TR->BR->BL)", (30, 50), 
                    cv2.FONT_HERSHEY_PLAIN, 2, (0, 0, 255), 2)
        for pt in corners:
            cv2.circle(img, pt, 5, (0, 0, 255), -1)
        if len(corners) > 1:
            cv2.polylines(img, [np.array(corners)], False, (255, 255, 0), 2)
    else:
        # Draw Chassis
        cv2.polylines(img, [np.array(corners)], True, BORDER_COLOR, 4)
        
        img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        results = hands.process(img_rgb)
        
        # Interaction Logic
        active_idx = -1
        is_clicking = False
        
        if results.multi_hand_landmarks:
            for hand_lms in results.multi_hand_landmarks:
                mp_draw.draw_landmarks(img, hand_lms, mp_hands.HAND_CONNECTIONS)
                
                h, w, _ = img.shape
                x8, y8 = int(hand_lms.landmark[8].x * w), int(hand_lms.landmark[8].y * h)
                x12, y12 = int(hand_lms.landmark[12].x * w), int(hand_lms.landmark[12].y * h)
                
                # Check Pinch
                if np.hypot(x8-x12, y8-y12) < 40:
                    is_clicking = True
                    
                for i, btn in enumerate(buttons):
                    if btn.is_inside(x8, y8):
                        active_idx = i
                        break
        
        # Draw Buttons
        curr_time = time.time()
        for i, btn in enumerate(buttons):
            if i == active_idx:
                if is_clicking and (curr_time - last_click_time > CLICK_COOLDOWN):
                    btn.draw(img, state="press")
                    last_click_time = curr_time
                    # Key Press
                    try:
                        if btn.text == "Space": keyboard.press(Key.space); keyboard.release(Key.space)
                        elif btn.text == "Del": keyboard.press(Key.backspace); keyboard.release(Key.backspace)
                        elif btn.text == "Ent": keyboard.press(Key.enter); keyboard.release(Key.enter)
                        else: keyboard.press(btn.text.lower()); keyboard.release(btn.text.lower())
                    except: pass
                else:
                    btn.draw(img, state="hover")
            else:
                btn.draw(img, state="default")

    cv2.imshow("Inverted Keyboard", img)
    k = cv2.waitKey(1)
    if k == ord('q'): break
    if k == ord('r'): # Reset
        corners = []; buttons = []; calibrated = False

cap.release()
cv2.destroyAllWindows()