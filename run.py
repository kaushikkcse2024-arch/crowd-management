"""
run.py — start the Crowd Management backend.
Usage:  python run.py
"""
import eventlet
eventlet.monkey_patch()

from backend.app import create_app
from backend.extensions import socketio
from backend import config

app = create_app()

if __name__ == "__main__":
    print(f"🚀  Crowd Management API running on http://0.0.0.0:{config.PORT}")
    socketio.run(app, host="0.0.0.0", port=config.PORT,
                 debug=config.DEBUG, use_reloader=False)
