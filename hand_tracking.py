import os
import cv2
import pygame
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision


class HandTracker:
    def __init__(self, screen_width=800, screen_height=600):
        self.screen_width = screen_width
        self.screen_height = screen_height

        self.cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        if not self.cap.isOpened():
            self.cap = cv2.VideoCapture(0)

        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

        current_dir = os.path.dirname(os.path.abspath(__file__))
        model_path = os.path.join(current_dir, "hand_landmarker.task")

        base_options = python.BaseOptions(model_asset_path=model_path)
        options = vision.HandLandmarkerOptions(
            base_options=base_options,
            num_hands=1
        )
        self.detector = vision.HandLandmarker.create_from_options(options)

        self.last_frame = None
        self.last_hand_pos = None

    def camera_ready(self):
        return self.cap is not None and self.cap.isOpened()

    def get_hand_position(self):
        if not self.camera_ready():
            return None

        ok, frame = self.cap.read()
        if not ok or frame is None:
            return None

        frame = cv2.flip(frame, 1)
        self.last_frame = frame.copy()

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        result = self.detector.detect(mp_image)

        if result.hand_landmarks:
            hand = result.hand_landmarks[0]
            x = int(hand[8].x * self.screen_width)
            y = int(hand[8].y * self.screen_height)
            self.last_hand_pos = (x, y)
            return self.last_hand_pos

        self.last_hand_pos = None
        return None

    def get_preview_surface(self, width, height):
        if self.last_frame is None:
            return None

        frame = cv2.resize(self.last_frame, (width, height))
        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        surface = pygame.surfarray.make_surface(frame.swapaxes(0, 1))
        return surface

    def release(self):
        if self.cap is not None:
            self.cap.release()