"""
config_manager.py — Persistent Configuration Manager
Loads/saves settings from config.json
"""

import json
import os
import logging

log = logging.getLogger("ConfigManager")

DEFAULT_CONFIG = {
    # Feature toggles
    "gesture_enabled": True,
    "face_enabled": True,
    "voice_enabled": True,
    "assistant_enabled": True,
    "skeleton_enabled": True,
    "face_mesh_visible": False,
    "fps_display": True,

    # Sensitivity
    "gesture_sensitivity": 7,
    "blink_threshold": 0.22,
    "action_cooldown": 0.4,
    "gesture_cooldown": 0.9,

    # Voice
    "voice_lang": "en-US",
    "custom_phrases": [],

    # System
    "browser_url": "https://google.com",
    "camera_index": 0,
    "camera_width": 640,
    "camera_height": 480,

    # Accessibility presets
    "profile": "default",  # default | hands_only | face_only | voice_only
    
    # Custom Mappings
    "gesture_map": {
        "FIST":       "media_play_pause",
        "OPEN_PALM":  "stop",
        "VICTORY":    "screenshot",
        "THREE":      "volume_up",
        "FOUR":       "volume_down",
        "THUMBS_UP":  "scroll_up",
        "PINKY":      "scroll_down",
        "OK":         "left_click",
        "CALL_ME":    "open_browser",
        "ROCK":       "mute_toggle"
    }
}

CONFIG_PATH = os.path.join(os.path.dirname(__file__), "config.json")


class ConfigManager:
    def __init__(self):
        self._cfg = dict(DEFAULT_CONFIG)
        self._load()

    def _load(self):
        if os.path.exists(CONFIG_PATH):
            try:
                with open(CONFIG_PATH, "r") as f:
                    saved = json.load(f)
                self._cfg.update(saved)
                log.info("✅ Config loaded from config.json")
            except Exception as e:
                log.warning(f"⚠️ Could not load config: {e}. Using defaults.")
        else:
            self._save()

    def _save(self):
        try:
            with open(CONFIG_PATH, "w") as f:
                json.dump(self._cfg, f, indent=2)
        except Exception as e:
            log.error(f"Could not save config: {e}")

    def get(self, key, default=None):
        return self._cfg.get(key, default)

    def set(self, key, value):
        self._cfg[key] = value
        self._save()

    def toggle(self, key):
        current = self._cfg.get(key, False)
        self._cfg[key] = not current
        self._save()
        return self._cfg[key]

    def all(self):
        return dict(self._cfg)

    def apply_profile(self, profile: str):
        """Accessibility profiles for different disabilities"""
        profiles = {
            "default": {
                "gesture_enabled": True,
                "face_enabled": True,
                "voice_enabled": True,
            },
            "hands_only": {
                "gesture_enabled": True,
                "face_enabled": False,
                "voice_enabled": False,
            },
            "face_only": {
                "gesture_enabled": False,
                "face_enabled": True,
                "voice_enabled": False,
            },
            "voice_only": {
                "gesture_enabled": False,
                "face_enabled": False,
                "voice_enabled": True,
            },
            "face_voice": {
                "gesture_enabled": False,
                "face_enabled": True,
                "voice_enabled": True,
            },
        }
        if profile in profiles:
            self._cfg.update(profiles[profile])
            self._cfg["profile"] = profile
            self._save()
            log.info(f"✅ Profile applied: {profile}")
        else:
            log.warning(f"Unknown profile: {profile}")

    def update_gesture_map(self, gesture: str, action: str):
        if "gesture_map" not in self._cfg:
            self._cfg["gesture_map"] = dict(DEFAULT_CONFIG["gesture_map"])
        self._cfg["gesture_map"][gesture] = action
        self._save()
        log.info(f"✅ Mapped {gesture} to {action}")
