import os
import cv2
import pygame
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision


class CalibrationScreen:
    def __init__(self, screen_width=1000, screen_height=700):
        self.screen_width = screen_width
        self.screen_height = screen_height

        pygame.init()
        self.screen = pygame.display.set_mode((self.screen_width, self.screen_height))
        pygame.display.set_caption("Calibration - Player 1")
        self.clock = pygame.time.Clock()

        self.font_title = pygame.font.SysFont("arial", 42, bold=True)
        self.font_big = pygame.font.SysFont("arial", 28, bold=True)
        self.font_small = pygame.font.SysFont("arial", 22, bold=True)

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

        self.hand_pos = None
        self.player_ready = False
        self.ready_count = 0
        self.required_ready_frames = 20

    def get_hand_position(self):
        ok, frame = self.cap.read()
        if not ok:
            return None, None

        frame = cv2.flip(frame, 1)
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        result = self.detector.detect(mp_image)

        hand_pos = None
        if result.hand_landmarks:
            hand = result.hand_landmarks[0]
            x = int(hand[8].x * self.screen_width)
            y = int(hand[8].y * self.screen_height)
            hand_pos = (x, y)

        return frame, hand_pos

    def cv2_to_pygame(self, frame):
        frame = cv2.resize(frame, (700, 420))
        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        surface = pygame.surfarray.make_surface(frame.swapaxes(0, 1))
        return surface

    def update_ready_state(self):
        if self.hand_pos is not None:
            x, _ = self.hand_pos
            if x < self.screen_width // 2:
                self.ready_count += 1
            else:
                self.ready_count = 0
        else:
            self.ready_count = 0

        self.player_ready = self.ready_count >= self.required_ready_frames

    def draw_interface(self, camera_surface):
        self.screen.fill((20, 20, 30))

        title = self.font_title.render("CALIBRATION", True, (255, 255, 255))
        self.screen.blit(title, title.get_rect(center=(self.screen_width // 2, 60)))

        cam_x = (self.screen_width - 700) // 2
        cam_y = 120
        self.screen.blit(camera_surface, (cam_x, cam_y))
        pygame.draw.rect(self.screen, (255, 255, 255), (cam_x, cam_y, 700, 420), 3)

        mid_x = cam_x + 350
        pygame.draw.line(self.screen, (255, 220, 0), (mid_x, cam_y), (mid_x, cam_y + 420), 3)

        p1_text = self.font_big.render("P1", True, (255, 220, 0))
        self.screen.blit(p1_text, (cam_x + 160, cam_y + 10))

        if self.player_ready:
            status_text = "PLAYER 1: READY"
            status_color = (80, 255, 120)
        else:
            status_text = "PLAYER 1: WAITING..."
            status_color = (255, 100, 100)

        status_surface = self.font_big.render(status_text, True, status_color)
        self.screen.blit(status_surface, status_surface.get_rect(center=(self.screen_width // 2, 580)))

        if self.hand_pos is not None:
            hx, hy = self.hand_pos
            draw_x = cam_x + int(hx * 700 / self.screen_width)
            draw_y = cam_y + int(hy * 420 / self.screen_height)

            pygame.draw.circle(self.screen, (0, 255, 0), (draw_x, draw_y), 10)
            pygame.draw.circle(self.screen, (255, 255, 255), (draw_x, draw_y), 18, 2)

        guide_1 = self.font_small.render("Dat tay vao nua ben trai de xac nhan Player 1", True, (220, 220, 220))
        guide_2 = self.font_small.render("Nhan ENTER de vao game khi da READY", True, (220, 220, 220))

        self.screen.blit(guide_1, guide_1.get_rect(center=(self.screen_width // 2, 630)))
        self.screen.blit(guide_2, guide_2.get_rect(center=(self.screen_width // 2, 660)))

    def run(self):
        running = True
        calibration_done = False

        while running:
            self.clock.tick(60)

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False

                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False

                    if event.key == pygame.K_RETURN and self.player_ready:
                        calibration_done = True
                        running = False

            frame, self.hand_pos = self.get_hand_position()

            if frame is not None:
                self.update_ready_state()
                camera_surface = self.cv2_to_pygame(frame)
                self.draw_interface(camera_surface)

            pygame.display.flip()

        self.cap.release()
        return calibration_done