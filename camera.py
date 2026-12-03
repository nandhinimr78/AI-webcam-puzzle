import cv2
from PIL import Image
import numpy as np


class CameraHandler:
    def __init__(self):
        self.cap = None

    def start(self):
        try:
            # Already opened-na reuse pannum
            if self.cap is not None and self.cap.isOpened():
                return True

            self.cap = cv2.VideoCapture(0)

            # Camera resolution
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

            if not self.cap.isOpened():
                self.cap.release()
                self.cap = None
                return False

            return True

        except Exception as e:
            print("Camera Start Error:", e)
            return False

    def stop(self):
        if self.cap is not None:
            self.cap.release()
            self.cap = None

    def capture_frame(self):
        # Camera open illa-na open panna try pannum
        if self.cap is None:
            if not self.start():
                return None

        success, frame = self.cap.read()

        print("Capture Success:", success)

        if not success or frame is None:
            return None

        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        return Image.fromarray(frame)

    def draw_puzzle_overlay(
        self,
        frame,
        puzzle,
        hand_landmarks=None,
        hand_tracker=None
    ):

        if frame is None:
            return None, False

        h, w = frame.shape[:2]

        grid_size = puzzle.grid_size

        cell_w = w // grid_size
        cell_h = h // grid_size

        # Draw Grid
        for i in range(grid_size + 1):

            cv2.line(
                frame,
                (i * cell_w, 0),
                (i * cell_w, h),
                (0, 255, 0),
                2
            )

            cv2.line(
                frame,
                (0, i * cell_h),
                (w, i * cell_h),
                (0, 255, 0),
                2
            )

        # Gesture logic later
        swap_performed = False

        return frame, swap_performed

    def get_frame_for_streamlit(self):

        if self.cap is None:
            if not self.start():
                return None

        success, frame = self.cap.read()

        if not success or frame is None:
            return None

        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        return frame