import cv2
import sys

def check_cam():
    print("Trying default camera 0...")
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Failed to open 0. Trying 0 with DSHOW...")
        if sys.platform == "win32":
            cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    
    if cap.isOpened():
        ret, frame = cap.read()
        if ret:
            print("Successfully read a frame from the camera!")
        else:
            print("Opened camera but failed to read a frame.")
        cap.release()
    else:
        print("Could not open camera at all.")

if __name__ == "__main__":
    check_cam()
