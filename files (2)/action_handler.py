"""
action_handler.py — System Action Executor
Handles all OS-level actions triggered by gestures, face events, and voice.
"""

import pyautogui
import subprocess
import platform
import time
import logging
import datetime

log = logging.getLogger("ActionHandler")
pyautogui.FAILSAFE = False


class ActionHandler:
    def __init__(self, config):
        self.config = config
        self.last_action = {}
        self.OS = platform.system()

        self.ACTION_MAP = {
            "scroll_up":        self._scroll_up,
            "scroll_down":      self._scroll_down,
            "page_up":          lambda: pyautogui.press("pageup"),
            "page_down":        lambda: pyautogui.press("pagedown"),
            "go_top":           lambda: pyautogui.hotkey("ctrl", "home"),
            "go_bottom":        lambda: pyautogui.hotkey("ctrl", "end"),
            "left_click":       pyautogui.click,
            "right_click":      lambda: pyautogui.click(button="right"),
            "double_click":     pyautogui.doubleClick,
            "zoom_in":          self._zoom_in,
            "zoom_out":         self._zoom_out,
            "volume_up":        self._volume_up,
            "volume_down":      self._volume_down,
            "mute_toggle":      self._mute,
            "media_play_pause": lambda: pyautogui.press("playpause"),
            "screenshot":       self._screenshot,
            "next_tab":         lambda: pyautogui.hotkey("ctrl", "tab"),
            "prev_tab":         lambda: pyautogui.hotkey("ctrl", "shift", "tab"),
            "close_tab":        lambda: pyautogui.hotkey("ctrl", "w"),
            "new_tab":          lambda: pyautogui.hotkey("ctrl", "t"),
            "copy":             lambda: pyautogui.hotkey("ctrl", "c"),
            "paste":            lambda: pyautogui.hotkey("ctrl", "v"),
            "undo":             lambda: pyautogui.hotkey("ctrl", "z"),
            "open_browser":     self._open_browser,
            "open_whatsapp":    self._open_whatsapp,
            "stop":             lambda: log.info("🛑 Stop command received"),
        }

    def execute(self, action_key: str):
        if not action_key:
            return
            
        now = time.time()
        last = self.last_action.get(action_key, 0)
        cooldown = self.config.get("action_cooldown", 0.4)
        if now - last < cooldown:
            return
            
        # Handle Dynamic URL Launching
        if str(action_key).startswith("open_url:"):
            self.last_action[action_key] = now
            url = action_key.split("open_url:")[1]
            try:
                import webbrowser
                log.info(f"🌐 Launching URL: {url}")
                webbrowser.open(url)
            except Exception as e:
                log.error(f"Failed to open URL {url}: {e}")
            return
            
        # Handle Dynamic OS Commands
        if str(action_key).startswith("cmd:"):
            self.last_action[action_key] = now
            cmd = action_key.split("cmd:", 1)[1]
            try:
                import subprocess
                log.info(f"💻 Running Process: {cmd}")
                subprocess.Popen(cmd, shell=True)
            except Exception as e:
                log.error(f"Failed to run process {cmd}: {e}")
            return
            
        if action_key not in self.ACTION_MAP:
            log.debug(f"Unknown or empty action: {action_key}")
            return
            
        self.last_action[action_key] = now
        try:
            log.info(f"⚡ Action: {action_key}")
            self.ACTION_MAP[action_key]()
        except Exception as e:
            log.error(f"Action '{action_key}' failed: {e}")

    def _scroll_up(self):   pyautogui.scroll(5)
    def _scroll_down(self): pyautogui.scroll(-5)
    def _zoom_in(self):     pyautogui.hotkey("ctrl", "+")
    def _zoom_out(self):    pyautogui.hotkey("ctrl", "-")
    def _mute(self):        pyautogui.press("volumemute")

    def _volume_up(self):
        if self.OS == "Windows":
            try:
                from ctypes import cast, POINTER
                from comtypes import CLSCTX_ALL
                from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
                devices = AudioUtilities.GetSpeakers()
                interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
                volume = cast(interface, POINTER(IAudioEndpointVolume))
                cur = volume.GetMasterVolumeLevelScalar()
                volume.SetMasterVolumeLevelScalar(min(1.0, cur + 0.05), None)
                return
            except: pass
        pyautogui.press("volumeup")

    def _volume_down(self):
        if self.OS == "Windows":
            try:
                from ctypes import cast, POINTER
                from comtypes import CLSCTX_ALL
                from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
                devices = AudioUtilities.GetSpeakers()
                interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
                volume = cast(interface, POINTER(IAudioEndpointVolume))
                cur = volume.GetMasterVolumeLevelScalar()
                volume.SetMasterVolumeLevelScalar(max(0.0, cur - 0.05), None)
                return
            except: pass
        pyautogui.press("volumedown")

    def _screenshot(self):
        filename = f"screenshot_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        img = pyautogui.screenshot()
        img.save(filename)
        log.info(f"📸 Screenshot saved: {filename}")

    def _open_browser(self):
        url = self.config.get("browser_url", "https://google.com")
        if self.OS == "Windows":
            import os; os.startfile(url)
        elif self.OS == "Darwin":
            subprocess.Popen(["open", url])
        else:
            subprocess.Popen(["xdg-open", url])

    def _open_whatsapp(self):
        url = "https://web.whatsapp.com"
        if self.OS == "Windows":
            import os; os.startfile(url)
        elif self.OS == "Darwin":
            subprocess.Popen(["open", url])
        else:
            subprocess.Popen(["xdg-open", url])
