# server/app.py - Copy this entire code
from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from flask_socketio import SocketIO, emit
from flask_cors import CORS
import sqlite3
import hashlib
import secrets
import json
import threading
import time
from datetime import datetime, timedelta
from functools import wraps

app = Flask(__name__)
app.config['SECRET_KEY'] = '0bc4972aa6a64537a62e811024e1eab2'
CORS(app, resources={r"/*": {"origins": "*"}})
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')

# Initialize database
def init_db():
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (id INTEGER PRIMARY KEY, 
                  username TEXT UNIQUE, 
                  password TEXT,
                  api_key TEXT,
                  created_at TEXT,
                  expires_at TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS sessions
                 (session_id TEXT PRIMARY KEY,
                  username TEXT,
                  last_active TEXT)''')
    conn.commit()
    
    # Create default admin user (change password after first login)
    admin_pass = hashlib.sha256("admin123".encode()).hexdigest()
    try:
        c.execute("INSERT INTO users (username, password, api_key, created_at, expires_at) VALUES (?,?,?,?,?)",
                  ("admin", admin_pass, secrets.token_hex(16), datetime.now().isoformat(), 
                   (datetime.now() + timedelta(days=365)).isoformat()))
        conn.commit()
        print("[+] Default admin user created: admin / admin123")
    except:
        pass
    conn.close()

init_db()

# Store connected agents
connected_agents = {}

# Routes
@app.route('/')
def index():
    if 'username' in session:
        return render_template('dashboard.html', username=session['username'])
    return render_template('login.html')

@app.route('/api/login', methods=['POST'])
def login():
    data = request.json
    username = data.get('username')
    password = hashlib.sha256(data.get('password', '').encode()).hexdigest()
    
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    c.execute("SELECT username, expires_at FROM users WHERE username=? AND password=?", (username, password))
    user = c.fetchone()
    conn.close()
    
    if user:
        session['username'] = username
        return jsonify({"success": True, "username": username})
    return jsonify({"success": False, "error": "Invalid credentials"})

@app.route('/api/logout')
def logout():
    session.pop('username', None)
    return jsonify({"success": True})

@app.route('/api/features')
def get_features():
    if 'username' not in session:
        return jsonify({"error": "Not logged in"}), 401
    
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    c.execute("SELECT feature_name, is_enabled, settings FROM features WHERE username=?", (session['username'],))
    rows = c.fetchall()
    conn.close()
    
    features = {}
    for row in rows:
        features[row[0]] = {"enabled": bool(row[1]), "settings": json.loads(row[2])}
    
    return jsonify(features)

@app.route('/api/toggle', methods=['POST'])
def toggle_feature():
    if 'username' not in session:
        return jsonify({"error": "Not logged in"}), 401
    
    data = request.json
    feature = data.get('feature')
    enabled = data.get('enabled')
    
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    c.execute("INSERT OR REPLACE INTO features (username, feature_name, is_enabled, settings) VALUES (?,?,?,?)",
              (session['username'], feature, 1 if enabled else 0, "{}"))
    conn.commit()
    conn.close()
    
    # Send to agent if connected
    if session['username'] in connected_agents:
        socketio.emit('toggle_feature', {'feature': feature, 'enabled': enabled}, 
                      room=connected_agents[session['username']])
    
    return jsonify({"success": True})

@socketio.on('agent_connect')
def handle_agent_connect(data):
    username = data.get('username')
    api_key = data.get('api_key')
    
    # Verify API key
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    c.execute("SELECT username FROM users WHERE username=? AND api_key=?", (username, api_key))
    if c.fetchone():
        connected_agents[username] = request.sid
        print(f"[+] Agent connected for: {username}")
        emit('agent_connected', {'status': 'ok'})
    conn.close()

@socketio.on('agent_heartbeat')
def handle_heartbeat(data):
    for username, sid in connected_agents.items():
        if sid == request.sid:
            connected_agents[username] = sid

@socketio.on('disconnect')
def handle_disconnect():
    for username, sid in list(connected_agents.items()):
        if sid == request.sid:
            del connected_agents[username]
            print(f"[-] Agent disconnected: {username}")

if __name__ == '__main__':
    print("=" * 50)
    print("[+] ONLINE PANEL SERVER STARTING")
    print("[+] URL: http://localhost:5000")
    print("[+] Login: admin / admin123")
    print("=" * 50)
    socketio.run(app, host='0.0.0.0', port=5000, debug=True)