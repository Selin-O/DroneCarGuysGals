# Vision utilities: capture frames from camera for AI prompts.
import cv2
import time
from .config import CAMERA_INDEX, FRAME_INTERVAL_SECONDS

def open_camera(index: int = CAMERA_INDEX):
    cap = cv2.VideoCapture(index)
    if not cap.isOpened():
        raise RuntimeError(f"Cannot open camera index {index}")
    return cap

def capture_frame(cap, out_path: str = "scene.jpg") -> str:
    ret, frame = cap.read()
    if not ret:
        raise RuntimeError("Failed to read frame from camera")
    cv2.imwrite(out_path, frame)
    return out_path

def periodic_capture(cap, out_path="scene.jpg", interval=FRAME_INTERVAL_SECONDS):
    while True:
        path = capture_frame(cap, out_path)
        yield path
        time.sleep(interval)
