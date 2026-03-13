from flask import Flask
from .auth import auth_bp
from .admin import admin_bp, set_gate_controller, set_slot_detector
from .user import user_bp
from .stream import stream_bp, set_slot_detector as set_stream_detector

app = Flask(__name__)
app.secret_key = "super-secret-key"

# Register blueprints
app.register_blueprint(auth_bp)
app.register_blueprint(admin_bp)
app.register_blueprint(user_bp)
app.register_blueprint(stream_bp)

# Called from main.py
def attach_systems(slot_detector, gate_controller):
    set_slot_detector(slot_detector)
    set_gate_controller(gate_controller)
    set_stream_detector(slot_detector)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
