"""
gesture_engine.py — Hand Tracking & Gesture Recognition
Uses MediaPipe Hands to detect 21 landmarks and classify gestures.
"""

import cv2
import mediapipe as mp
import numpy as np
import math
import time
import logging

log = logging.getLogger("GestureEngine")

mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils
mp_drawing_styles = mp.solutions.drawing_styles


class GestureEngine:
    def __init__(self, config, action_handler):
        self.config = config
        self.action = action_handler
        self.hands = mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=2,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.6
        )
        self.last_gesture = None
        self.last_gesture_time = 0
        self.cooldown = 0.9  # seconds between repeated actions
        self.scroll_buffer = []
        self.pinch_start_dist = None
        self.prev_scroll_y = None
        self.cursor_smooth_x = 0
        self.cursor_smooth_y = 0
        self.smoothing = 0.3

    def process(self, frame, annotated_frame):
        if not self.config.get("gesture_enabled"):
            return {}

        h, w = frame.shape[:2]
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        rgb.flags.writeable = False
        results = self.hands.process(rgb)
        rgb.flags.writeable = True

        if not results.multi_hand_landmarks:
            return {}

        output = {}
        for idx, hand_lms in enumerate(results.multi_hand_landmarks):
            # Draw skeleton
            if self.config.get("skeleton_enabled", True):
                mp_drawing.draw_landmarks(
                    annotated_frame,
                    hand_lms,
                    mp_hands.HAND_CONNECTIONS,
                    mp_drawing_styles.get_default_hand_landmarks_style(),
                    mp_drawing_styles.get_default_hand_connections_style()
                )

            lm = hand_lms.landmark
            fingers = self._get_finger_states(lm)
            gesture, action_name = self._classify_gesture(lm, fingers, h, w)

            if gesture:
                output = {"gesture": gesture, "action": action_name, "fingers": fingers}
                now = time.time()
                # Continuous gestures (scroll, cursor) — no cooldown needed
                continuous = ["SCROLL", "CURSOR_MOVE", "PINCH_ZOOM"]
                if gesture in continuous:
                    self._trigger(gesture, lm, h, w)
                elif gesture != self.last_gesture or (now - self.last_gesture_time) > self.cooldown:
                    self._trigger(gesture, lm, h, w)
                    self.last_gesture = gesture
                    self.last_gesture_time = now

        return output

    def _get_finger_states(self, lm):
        """Returns list of [thumb, index, middle, ring, pinky] — 1=up, 0=down"""
        fingers = []
        # Thumb: tip x vs IP x (compare horizontally)
        fingers.append(1 if lm[4].x < lm[3].x else 0)
        # Other 4 fingers: tip y vs PIP y
        for tip_id in [8, 12, 16, 20]:
            fingers.append(1 if lm[tip_id].y < lm[tip_id - 2].y else 0)
        return fingers

    def _dist(self, a, b):
        return math.sqrt((a.x - b.x)**2 + (a.y - b.y)**2)

    def _classify_gesture(self, lm, fingers, h, w):
        thumb, index, middle, ring, pinky = fingers

        # ── FIST (all fingers down) ──
        if fingers == [0, 0, 0, 0, 0]:
            return "FIST", "Media Play/Pause"

        # ── OPEN PALM (all up) ──
        if fingers == [1, 1, 1, 1, 1]:
            return "OPEN_PALM", "Stop / Cancel"

        # ── POINTING (only index up) ──
        if fingers == [0, 1, 0, 0, 0]:
            return "CURSOR_MOVE", "Move Cursor"

        # ── VICTORY / PEACE (index + middle) ──
        if fingers == [0, 1, 1, 0, 0]:
            return "VICTORY", "Screenshot"

        # ── THREE FINGERS (index + middle + ring) ──
        if fingers == [0, 1, 1, 1, 0]:
            return "THREE", "Volume Up"

        # ── FOUR FINGERS ──
        if fingers == [0, 1, 1, 1, 1]:
            return "FOUR", "Volume Down"

        # ── THUMBS UP ──
        if fingers == [1, 0, 0, 0, 0]:
            return "THUMBS_UP", "Scroll Up"

        # ── THUMBS DOWN (thumb down, all others down) ──
        if fingers == [0, 0, 0, 0, 1]:
            return "PINKY", "Scroll Down"

        # ── PINCH (thumb + index close) ──
        pinch_dist = self._dist(lm[4], lm[8])
        if pinch_dist < 0.05:
            return "PINCH_ZOOM", "Zoom / Click"

        # ── SCROLL (index pointing, wrist movement) ──
        if fingers == [0, 1, 0, 0, 0]:
            return "SCROLL", "Scroll"

        # ── OK SIGN (thumb + index circle, others up) ──
        ok_dist = self._dist(lm[4], lm[8])
        if ok_dist < 0.06 and middle == 1 and ring == 1:
            return "OK", "Left Click"

        # ── CALL ME (thumb + pinky up) ──
        if thumb == 1 and index == 0 and middle == 0 and ring == 0 and pinky == 1:
            return "CALL_ME", "Open Browser"

        # ── ROCK (index + pinky up) ──
        if index == 1 and pinky == 1 and middle == 0 and ring == 0:
            return "ROCK", "Mute/Unmute"

        return None, None

    def _trigger(self, gesture, lm, h, w):
        """Map gesture to system action"""
        # Cursor movement
        if gesture == "CURSOR_MOVE":
            raw_x = lm[8].x * w
            raw_y = lm[8].y * h
            import pyautogui
            screen_w, screen_h = pyautogui.size()
            target_x = np.interp(raw_x, [0, w], [0, screen_w])
            target_y = np.interp(raw_y, [0, h], [0, screen_h])
            # Smooth
            self.cursor_smooth_x = self.cursor_smooth_x + self.smoothing * (target_x - self.cursor_smooth_x)
            self.cursor_smooth_y = self.cursor_smooth_y + self.smoothing * (target_y - self.cursor_smooth_y)
            pyautogui.moveTo(int(self.cursor_smooth_x), int(self.cursor_smooth_y))
            return

        # Pinch zoom / click
        if gesture == "PINCH_ZOOM":
            pinch_dist = self._dist(lm[4], lm[8])
            if self.pinch_start_dist is None:
                self.pinch_start_dist = pinch_dist
            delta = pinch_dist - self.pinch_start_dist
            if abs(delta) > 0.03:
                if delta > 0:
                    self.action.execute("zoom_in")
                else:
                    self.action.execute("zoom_out")
                self.pinch_start_dist = pinch_dist
            return
        else:
            self.pinch_start_dist = None

        # Scroll via wrist position
        if gesture == "SCROLL":
            wrist_y = lm[0].y
            if self.prev_scroll_y is not None:
                delta = (wrist_y - self.prev_scroll_y) * 100
                if abs(delta) > 0.5:
                    import pyautogui
                    pyautogui.scroll(int(-delta * 3))
            self.prev_scroll_y = wrist_y
            return
        else:
            self.prev_scroll_y = None

        # Static gesture actions mapped dynamically from config
        gesture_map = self.config.get("gesture_map", {})
        if gesture in gesture_map:
            self.action.execute(gesture_map[gesture])
