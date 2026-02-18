# Virtual Keyboard Documentation

This document explains the implementation of the Virtual Keyboard using OpenCV and MediaPipe.

## Overview

The `virtual_keyboard.py` script creates an augmented reality-style keyboard on your webcam feed. It detects your hand landmarks and allows you to type by "clicking" on virtual keys.

## Dependencies

- **OpenCV (`cv2`)**: Used for video capture, image processing, and drawing the interface.
- **MediaPipe (`mediapipe`)**: Used for robust hand tracking and landmark detection.
- **NumPy (`numpy`)**: Used for mathematical operations (calculating distances).
- **Pynput (`pynput`)**: Used to simulate system-wide keyboard presses.

## Code Structure

### 1. Initialization
The script starts by initializing the webcam, MediaPipe Hands solution, and the Pynput keyboard controller.

```python
cap = cv2.VideoCapture(0)
# ...
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(...)
keyboard = Controller()
```

### 2. Button Class
The `Button` class encapsulates the properties and behavior of a single key.
- `__init__`: Sets position, text, and size.
- `draw`: Renders the button on the image. It handles color changes for pressed states.

### 3. Layout Setup
The keyboard layout is defined as a list of lists representing rows of keys (QWERTY). We generate `Button` objects for each key and store them in a list.

```python
keys = [["Q", "W", "E", ...], ...]
# Loop to create Button objects
```

### 4. Main Loop
The `while True` loop processes every frame from the webcam.

#### A. Hand Tracking
`hands.process(img_rgb)` detects hands in the frame. If hands are found, we draw landmarks using `mp_draw.draw_landmarks`.

#### B. Interaction Logic
We track the position of the **Index Finger Tip (Landmark 8)** and **Middle Finger Tip (Landmark 12)**.

- **Hover Detection**: We can check if the index finger coordinates generic `(x8, y8)` are inside the bounding box of any `Button`.
- **Click Detection**: We calculate the Euclidean distance between the Index Finger Tip and Middle Finger Tip.
    - If the distance is below a threshold (e.g., 50 pixels) AND the finger is hovering over a button, we register a click.
    - **Cooldown**: A `click_cooldown` (0.5s) prevents accidental double-typing.

#### C. Key Press Simulation
When a click is validated, we use `keyboard.press(btn.text)` and `keyboard.release(btn.text)` to send the keystroke to the operating system.

## Usage

1. Run the script: `python virtual_keyboard/virtual_keyboard.py`.
2. Ensure the "Virtual Keyboard" window is focused or visible.
3. Bring your hand into the camera view.
4. Hover your index finger over a key.
5. Bring your middle finger close to your index finger (like a pinching or tapping motion) to "click" the key.
6. To exit, press 'q' on your physical keyboard.

> **Note**: On macOS, you may need to grant "Input Monitoring" permissions to your terminal or IDE for `pynput` to control the keyboard.
