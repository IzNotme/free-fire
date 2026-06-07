# agent/agent.py - Runs on your gaming PC
import socketio
import requests
import time
import threading
import json
import hashlib
import platform

# Configuration
SERVER_URL = "http://localhost:5000"
USERNAME = "admin"
API_KEY = "local_agent_key"  # Same as in dashboard

# Feature states
features = {
    "aimbot": False,
    "sniper_scope": False,
    "sniper_aim": False,
    "sniper_switch": False,
    "m82b_switch": False,
    "speed_30x": False,
    "glich_fire": False,
    "chams_moco": False,
    "stream_mode": False,
    "mute_sound": False
}

class GameMemory:
    def __init__(self):
        self.process_handle = None
        self.is_attached = False
    
    def attach(self):
        print("[*] Attempting to attach to game...")
        # Add your game memory attachment logic here
        # Example using pymem:
        try:
            import pymem
            self.process_handle = pymem.Pymem("Game.exe")
            self.is_attached = True
            print("[+] Attached to game!")
            return True
        except:
            print("[!] Game not running. Waiting...")
            return False
    
    def write_memory(self, address, value, value_type="int"):
        # Implementation for memory writing
        pass

memory = GameMemory()

class FeatureController:
    @staticmethod
    def toggle_aimbot(enabled):
        print(f"[*] Aimbot: {'ON' if enabled else 'OFF'}")
        if enabled:
            # Start aimbot thread
            pass
    
    @staticmethod
    def toggle_sniper_scope(enabled):
        print(f"[*] Sniper Scope: {'ON' if enabled else 'OFF'}")
    
    @staticmethod
    def toggle_speed_30x(enabled):
        print(f"[*] 30x Speed: {'ON' if enabled else 'OFF'}")
    
    @staticmethod
    def toggle_glich_fire(enabled):
        print(f"[*] Glich Fire: {'ON' if enabled else 'OFF'}")
    
    @staticmethod
    def toggle_chams(enabled):
        print(f"[*] Chams/Moco: {'ON' if enabled else 'OFF'}")

# Socket.IO Client
sio = socketio.Client()

@sio.event
def connect():
    print("[+] Connected to panel server!")
    sio.emit('agent_connect', {
        'username': USERNAME,
        'api_key': API_KEY
    })

@sio.event
def toggle_feature(data):
    feature = data.get('feature')
    enabled = data.get('enabled')
    
    features[feature] = enabled
    
    # Call appropriate controller
    if feature == 'aimbot':
        FeatureController.toggle_aimbot(enabled)
    elif feature == 'sniper_scope':
        FeatureController.toggle_sniper_scope(enabled)
    elif feature == 'speed_30x':
        FeatureController.toggle_speed_30x(enabled)
    elif feature == 'glich_fire':
        FeatureController.toggle_glich_fire(enabled)
    elif feature == 'chams_moco':
        FeatureController.toggle_chams(enabled)
    
    print(f"[+] {feature} = {enabled}")

@sio.event
def disconnect():
    print("[-] Disconnected from server")

def heartbeat_loop():
    while True:
        time.sleep(30)
        if sio.connected:
            sio.emit('agent_heartbeat', {'timestamp': time.time()})

def game_monitor_loop():
    while True:
        if not memory.is_attached:
            memory.attach()
        time.sleep(5)

if __name__ == "__main__":
    print("=" * 50)
    print("[+] GAMING PANEL AGENT STARTING")
    print(f"[+] Server: {SERVER_URL}")
    print("[+] Waiting for commands...")
    print("=" * 50)
    
    # Start heartbeat thread
    threading.Thread(target=heartbeat_loop, daemon=True).start()
    
    # Start game monitor
    threading.Thread(target=game_monitor_loop, daemon=True).start()
    
    # Connect to server
    try:
        sio.connect(SERVER_URL)
        sio.wait()
    except Exception as e:
        print(f"[!] Connection error: {e}")
        input("Press Enter to exit...")