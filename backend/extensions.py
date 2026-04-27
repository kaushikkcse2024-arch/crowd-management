"""
Shared Flask extensions (initialised without app to support factory pattern).
"""
from flask_sqlalchemy import SQLAlchemy
from flask_socketio  import SocketIO

db       = SQLAlchemy()
socketio = SocketIO(cors_allowed_origins="*", async_mode="eventlet")
