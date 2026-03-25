import os
import sys
import logging
import socket
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS

from config_manager import ConfigManager
from action_handler import ActionHandler
from voice_engine import VoiceEngine

logging.basicConfig(level=logging.INFO, format='[%(asctime)s] %(levelname)s: %(message)s')
log = logging.getLogger("GestureOS-Backend")

app = Flask(__name__)
CORS(app)

config = ConfigManager()
action_handler = ActionHandler(config)

# Voice operates securely in the background without MediaPipe
voice_engine = VoiceEngine(config, action_handler)

@app.route("/")
@app.route("/gestureos_dashboard.html")
def index():
    html_path = os.path.join(os.path.dirname(__file__), "gestureos_dashboard.html")
    with open(html_path, "r", encoding="utf-8") as f:
        return f.read()

@app.route('/logo.jpg')
def serve_logo():
    return send_from_directory(os.path.dirname(__file__), 'logo.jpg')

@app.route('/api/execute', methods=['POST'])
def execute():
    data = request.json
    action = data.get("action")
    if action and action != "none":
        action_handler.execute(action)
        return jsonify({"status": "success", "action": action})
    return jsonify({"status": "ignored"}), 200

@app.route('/api/status', methods=['GET'])
def status():
    return jsonify({
        "status": "running",
        "config": config.all()
    })

@app.route('/api/config', methods=['POST'])
def update_config():
    data = request.json
    if data:
        for key, val in data.items():
            config.set(key, val)
    return jsonify({"status": "success", "config": config.all()})

@app.route('/api/mapping', methods=['POST'])
def mapping():
    data = request.json
    gesture = data.get("gesture")
    action = data.get("action")
    if gesture and action:
        config.update_gesture_map(gesture, action)
        return jsonify({"status": "success"})
    return jsonify({"status": "error"}), 400

@app.route('/api/custom_voice', methods=['POST'])
def update_custom_voice():
    data = request.json
    custom = config.get("custom_phrases", [])
    if data.get('action_type') == 'delete':
        custom = [c for c in custom if c.get('phrase') != data.get('phrase')]
    else:
        # Check if already exists, then update or append
        phrase = data.get("phrase", "").lower().strip()
        custom = [c for c in custom if c.get('phrase') != phrase]
        if phrase:
            custom.append({"phrase": phrase, "action": data.get("action", "")})
    
    config.update({"custom_phrases": custom})
    return jsonify({"status": "success", "custom_phrases": custom})

@app.route('/api/ip', methods=['GET'])
def get_ip():
    hostname = socket.gethostname()
    local_ip = socket.gethostbyname(hostname)
    return jsonify({"ip": local_ip})

if __name__ == "__main__":
    log.info("🚀 GestureOS Secure Remote Engine Started.")
    
    import threading
    t = threading.Thread(target=voice_engine.listen_loop, daemon=True)
    t.start()
    
    import logging as flask_logging
    flask_log = flask_logging.getLogger('werkzeug')
    flask_log.setLevel(flask_logging.ERROR)
    
    from werkzeug.serving import make_server
    
    class ServerThread(threading.Thread):
        def __init__(self, app, port, ssl_context=None):
            threading.Thread.__init__(self, daemon=True)
            self.server = make_server('0.0.0.0', port, app, ssl_context=ssl_context)
        def run(self):
            self.server.serve_forever()
            
    # PC Localhost Server (HTTP matches localhost strict security natively without warnings)
    http_server = ServerThread(app, 5000)
    http_server.start()
    log.info("🖥️  PC Dashboard: http://localhost:5000")
    
    # Mobile Remote Server (HTTPS required for camera access over network IP)
    https_server = ServerThread(app, 5001, ssl_context='adhoc')
    https_server.start()
    log.info("📱 Mobile Sensor: https://0.0.0.0:5001")
    
    # Keep main thread alive
    try:
        while True:
            t.join(1)
    except KeyboardInterrupt:
        pass
