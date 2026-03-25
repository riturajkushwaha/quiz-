"""
face_engine.py — Facial Expression & Head Movement Detection
Uses MediaPipe Face Mesh for 468 landmarks.
Detects: blinks, smile, eyebrow raise, head tilt, nod.
"""

import cv2
import mediapipe as mp
import numpy as np
import time
import math
import logging

log = logging.getLogger("FaceEngine")

mp_face_mesh = mp.solutions.face_mesh
mp_drawing = mp.solutions.drawing_utils
mp_drawing_styles = mp.solutions.drawing_styles


class FaceEngine:
    def __init__(self, config, action_handler):
        self.config = config
        self.action = action_handler
        self.face_mesh = mp_face_mesh.FaceMesh(
            max_num_faces=1,
            refine_landmarks=True,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        )
        # Blink tracking
        self.left_blink_counter = 0
        self.right_blink_counter = 0
        self.both_blink_counter = 0
        self.blink_threshold = 0.22
        self.blink_cooldown = 0
        self.last_blink_time = 0

        # Head pose tracking
        self.prev_nose_x = None
        self.prev_nose_y = None
        self.nod_counter = 0
        self.head_cooldown = 0

        # Smile tracking
        self.smile_frames = 0
        self.smile_cooldown = 0

        # Eyebrow raise
        self.brow_raise_frames = 0
        self.brow_cooldown = 0

    def _eye_aspect_ratio(self, lm, eye_indices):
        """Compute Eye Aspect Ratio (EAR) for blink detection"""
        # Vertical
        v1 = self._lm_dist(lm, eye_indices[1], eye_indices[5])
        v2 = self._lm_dist(lm, eye_indices[2], eye_indices[4])
        # Horizontal
        h = self._lm_dist(lm, eye_indices[0], eye_indices[3])
        if h == 0:
            return 0
        ear = (v1 + v2) / (2.0 * h)
        return ear

    def _lm_dist(self, lm, i, j):
        dx = lm[i].x - lm[j].x
        dy = lm[i].y - lm[j].y
        return math.sqrt(dx * dx + dy * dy)

    def process(self, frame, annotated_frame):
        if not self.config.get("face_enabled"):
            return {}

        h, w = frame.shape[:2]
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        rgb.flags.writeable = False
        results = self.face_mesh.process(rgb)
        rgb.flags.writeable = True

        if not results.multi_face_landmarks:
            return {}

        face_lm = results.multi_face_landmarks[0].landmark
        event = None

        # ── MediaPipe Face Mesh landmark indices ──
        # Left eye: outer=33, top=159, top2=158, inner=133, bot=153, bot2=144
        # Right eye: outer=362, top=386, top2=385, inner=263, bot=380, bot2=374
        LEFT_EYE  = [33, 159, 158, 133, 153, 144]
        RIGHT_EYE = [362, 386, 385, 263, 380, 374]

        left_ear  = self._eye_aspect_ratio(face_lm, LEFT_EYE)
        right_ear = self._eye_aspect_ratio(face_lm, RIGHT_EYE)

        now = time.time()
        blink_thresh = self.config.get("blink_threshold", 0.22)

        left_closed  = left_ear < blink_thresh
        right_closed = right_ear < blink_thresh

        # ── Blink detection ──
        if (now - self.last_blink_time) > 0.8:  # cooldown 0.8s
            if left_closed and right_closed:
                self.both_blink_counter += 1
                if self.both_blink_counter >= 3:
                    event = "BOTH_BLINK"
                    self.action.execute("scroll_down")
                    self.last_blink_time = now
                    self.both_blink_counter = 0
            elif left_closed and not right_closed:
                self.left_blink_counter += 1
                if self.left_blink_counter >= 3:
                    event = "LEFT_WINK"
                    self.action.execute("left_click")
                    self.last_blink_time = now
                    self.left_blink_counter = 0
            elif right_closed and not left_closed:
                self.right_blink_counter += 1
                if self.right_blink_counter >= 3:
                    event = "RIGHT_WINK"
                    self.action.execute("right_click")
                    self.last_blink_time = now
                    self.right_blink_counter = 0
            else:
                # Reset counters if eyes open
                if not left_closed:  self.left_blink_counter = 0
                if not right_closed: self.right_blink_counter = 0
                if not (left_closed or right_closed): self.both_blink_counter = 0

        # ── Head Nod (up/down) ──
        nose = face_lm[1]
        if self.prev_nose_y is not None and not event:
            dy = nose.y - self.prev_nose_y
            if abs(dy) > 0.015:  # threshold
                self.nod_counter += 1
                if self.nod_counter >= 2 and (now - self.head_cooldown) > 1.0:
                    if dy > 0:
                        event = "HEAD_NOD_DOWN"
                        self.action.execute("scroll_down")
                    else:
                        event = "HEAD_NOD_UP"
                        self.action.execute("scroll_up")
                    self.head_cooldown = now
                    self.nod_counter = 0
            else:
                self.nod_counter = max(0, self.nod_counter - 1)
        self.prev_nose_y = nose.y

        # ── Head Tilt (left/right) ──
        if self.prev_nose_x is not None and not event:
            dx = nose.x - self.prev_nose_x
            if abs(dx) > 0.02 and (now - self.head_cooldown) > 1.0:
                if dx > 0:
                    event = "HEAD_RIGHT"
                    self.action.execute("next_tab")
                else:
                    event = "HEAD_LEFT"
                    self.action.execute("prev_tab")
                self.head_cooldown = now
        self.prev_nose_x = nose.x

        # ── Smile Detection ──
        # Mouth corners: 61 (left), 291 (right), top lip center: 13, chin: 152
        mouth_width = self._lm_dist(face_lm, 61, 291)
        face_height = self._lm_dist(face_lm, 10, 152)
        smile_ratio = mouth_width / (face_height + 0.001)

        if smile_ratio > 0.45 and not event:
            self.smile_frames += 1
            if self.smile_frames >= 5 and (now - self.smile_cooldown) > 2.0:
                event = "SMILE"
                self.action.execute("screenshot")
                self.smile_cooldown = now
                self.smile_frames = 0
        else:
            self.smile_frames = max(0, self.smile_frames - 1)

        # ── Eyebrow Raise ──
        # Eyebrow tip: 70 (left), 300 (right); Eye top: 159 (left), 386 (right)
        left_brow_dist  = self._lm_dist(face_lm, 70, 159)
        right_brow_dist = self._lm_dist(face_lm, 300, 386)
        brow_avg = (left_brow_dist + right_brow_dist) / 2

        if brow_avg > 0.04 and not event:
            self.brow_raise_frames += 1
            if self.brow_raise_frames >= 5 and (now - self.brow_cooldown) > 2.0:
                event = "EYEBROW_RAISE"
                self.action.execute("open_browser")
                self.brow_cooldown = now
                self.brow_raise_frames = 0
        else:
            self.brow_raise_frames = max(0, self.brow_raise_frames - 1)

        # ── Draw overlays ──
        if self.config.get("face_mesh_visible", False):
            mp_drawing.draw_landmarks(
                annotated_frame,
                results.multi_face_landmarks[0],
                mp_face_mesh.FACEMESH_TESSELATION,
                None,
                mp_drawing_styles.get_default_face_mesh_tesselation_style()
            )

        # Eye EAR indicators
        color_l = (0, 80, 255) if left_closed else (52, 211, 153)
        color_r = (0, 80, 255) if right_closed else (52, 211, 153)
        h_f, w_f = frame.shape[:2]
        cv2.putText(annotated_frame, f"L:{left_ear:.2f}", (8, 60),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.38, color_l, 1, cv2.LINE_AA)
        cv2.putText(annotated_frame, f"R:{right_ear:.2f}", (8, 76),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.38, color_r, 1, cv2.LINE_AA)

        return {"event": event, "left_ear": left_ear, "right_ear": right_ear}
