"""
voice_engine.py — Offline/Online Voice Command Recognition
Uses SpeechRecognition with Google (online) or Vosk (offline).
"""

import time
import logging
import threading

log = logging.getLogger("VoiceEngine")


class VoiceEngine:
    def __init__(self, config, action_handler):
        self.config = config
        self.action = action_handler
        self.running = False
        self._recognizer = None
        self._mic = None
        self._init_sr()

        # Command map: phrase → action_key
        self.commands = {
            # Navigation
            "scroll up":      "scroll_up",
            "scroll down":    "scroll_down",
            "go up":          "scroll_up",
            "go down":        "scroll_down",
            "page up":        "page_up",
            "page down":      "page_down",
            "top":            "go_top",
            "bottom":         "go_bottom",
            # Tabs
            "next tab":       "next_tab",
            "previous tab":   "prev_tab",
            "close tab":      "close_tab",
            "new tab":        "new_tab",
            # Media
            "play":           "media_play_pause",
            "pause":          "media_play_pause",
            "mute":           "mute_toggle",
            "volume up":      "volume_up",
            "volume down":    "volume_down",
            # System
            "screenshot":     "screenshot",
            "copy":           "copy",
            "paste":          "paste",
            "undo":           "undo",
            "zoom in":        "zoom_in",
            "zoom out":       "zoom_out",
            "click":          "left_click",
            "right click":    "right_click",
            "open browser":   "open_browser",
            "stop":           "stop",
            # Hindi commands
            "upar":           "scroll_up",
            "neeche":         "scroll_down",
            "band karo":      "close_tab",
            "screenshot lo":  "screenshot",
        }

    def _init_sr(self):
        try:
            import speech_recognition as sr
            self._recognizer = sr.Recognizer()
            self._recognizer.energy_threshold = 300
            self._recognizer.dynamic_energy_threshold = True
            self._recognizer.pause_threshold = 0.6
            self._mic = sr.Microphone()
            log.info("✅ SpeechRecognition initialized")
        except ImportError:
            log.warning("⚠️ speech_recognition not installed. Run: pip install SpeechRecognition")
        except Exception as e:
            log.warning(f"⚠️ Microphone init failed: {e}")

    def listen_loop(self):
        if not self._recognizer or not self._mic:
            log.warning("⚠️ Voice engine not available")
            return

        import speech_recognition as sr
        self.running = True
        log.info("🎤 Voice listening started...")

        with self._mic as source:
            self._recognizer.adjust_for_ambient_noise(source, duration=1)

        while self.running and self.config.get("voice_enabled"):
            try:
                with self._mic as source:
                    audio = self._recognizer.listen(source, timeout=3, phrase_time_limit=4)

                # Try Google (online) first, fallback to Sphinx (offline)
                text = None
                try:
                    lang = self.config.get("voice_lang", "en-US")
                    text = self._recognizer.recognize_google(audio, language=lang).lower()
                    log.info(f"🎤 Heard: '{text}'")
                except sr.UnknownValueError:
                    pass
                except sr.RequestError:
                    # Offline fallback
                    try:
                        text = self._recognizer.recognize_sphinx(audio).lower()
                        log.info(f"🎤 (offline) Heard: '{text}'")
                    except:
                        pass

                if text:
                    self._match_command(text)

            except sr.WaitTimeoutError:
                pass  # Normal — no speech detected
            except Exception as e:
                log.debug(f"Voice error: {e}")
                time.sleep(0.5)

    def _match_command(self, text):
        # Exact match first
        if text in self.commands:
            self.action.execute(self.commands[text])
            return

        # Partial match
        for phrase, action_key in self.commands.items():
            if phrase in text:
                log.info(f"🎤 Command matched: '{phrase}' → {action_key}")
                self.action.execute(action_key)
                return

        # Custom phrases from config
        for cp in self.config.get("custom_phrases", []):
            if cp.get("phrase", "").lower() in text:
                self.action.execute(cp.get("action", ""))
                return

        log.debug(f"🎤 No command matched for: '{text}'")

    def stop(self):
        self.running = False


