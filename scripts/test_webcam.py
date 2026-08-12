import cv2
import time

def test_webcam():
    print("Testing default backend (cv2.CAP_ANY)...")
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Failed to open with default backend.")
    else:
        print("Opened with default backend! Trying to read frame...")
        ret, frame = cap.read()
        if ret:
            print(f"Success! Read frame of shape {frame.shape}")
        else:
            print("Failed to read frame with default backend.")
        cap.release()
    
    print("\nTesting DirectShow backend (cv2.CAP_DSHOW)...")
    cap2 = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    if not cap2.isOpened():
        print("Failed to open with DSHOW.")
    else:
        print("Opened with DSHOW! Trying to read frame...")
        ret, frame = cap2.read()
        if ret:
            print(f"Success! Read frame of shape {frame.shape}")
        else:
            print("Failed to read frame with DSHOW.")
        cap2.release()

if __name__ == "__main__":
    test_webcam()
