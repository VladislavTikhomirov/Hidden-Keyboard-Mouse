import sys
import mediapipe
import os

print(f"Python Executable: {sys.executable}")
print(f"Python Version: {sys.version}")
print(f"MediaPipe Location: {os.path.dirname(mediapipe.__file__)}")
print(f"MediaPipe Version: {getattr(mediapipe, '__version__', 'Unknown')}")
print("MediaPipe attributes:", dir(mediapipe))

try:
    import mediapipe.python.solutions as solutions
    print("Successfully imported mediapipe.python.solutions")
except ImportError as e:
    print(f"Failed to import mediapipe.python.solutions: {e}")

try:
    from mediapipe import solutions
    print("Successfully imported solutions from mediapipe")
except ImportError as e:
    print(f"Failed to import solutions from mediapipe: {e}")
