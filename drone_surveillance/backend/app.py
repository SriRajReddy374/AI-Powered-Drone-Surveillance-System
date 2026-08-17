"""
backend/app.py
FastAPI backend — serves live stats, events, and video stream via WebSocket.
Run: uvicorn backend.app:app --reload --port 8000
"""

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Depends, Security, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel
from typing import List, Optional
import shutil
import asyncio
import json
import os
import yaml
import cv2
import numpy as np

app = FastAPI(title="Drone Surveillance API", version="1.0.0")

# ── CORS for React frontend ──────────────────────────────────
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_PATH = os.path.join(ROOT, "configs", "config.yaml")

with open(CONFIG_PATH, encoding='utf-8') as f:
    _cfg = yaml.safe_load(f)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Allow all for local dev
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Auth State ───────────────────────────────────────────────
USERS_FILE = os.path.join(ROOT, "data", "users.json")

def load_users():
    if not os.path.exists(USERS_FILE):
        default_users = {
            "sai bhargav": "2212",
            "sri raj": "2212",
            "revanth": "2212",
            "amar": "2212"
        }
        os.makedirs(os.path.dirname(USERS_FILE), exist_ok=True)
        with open(USERS_FILE, "w") as f:
            json.dump(default_users, f, indent=4)
        return default_users
    with open(USERS_FILE, "r") as f:
        return json.load(f)

def save_users(users_dict):
    with open(USERS_FILE, "w") as f:
        json.dump(users_dict, f, indent=4)

class LoginRequest(BaseModel):
    username: str
    password: str

class UpdateUserRequest(BaseModel):
    current_username: str
    new_username: str
    new_password: str

class AddUserRequest(BaseModel):
    current_username: str
    new_username: str
    new_password: str

# ── In-memory state ──────────────────────────────────────────
class SystemState:
    active_tracks: list = []
    alert_events:  list = []
    session_stats: dict = {}
    is_running:    bool = False
    is_paused:     bool = False
    latest_frame:  Optional[np.ndarray] = None
    filter_mode:   str = "both"
    detector_ref:  Optional[any] = None 
    current_source: str = "0"

state = SystemState()
ws_clients: List[WebSocket] = []

# ── Pipeline Engine ──────────────────────────────────────────
from engine import SurveillanceEngine
engine = SurveillanceEngine(CONFIG_PATH, state, lambda x: push_alert(x), lambda y: update_frame(y))

# ── WebSocket broadcast helper ────────────────────────────────
# ... (broadcast function)
async def broadcast(data: dict):
    dead = []
    for ws in ws_clients:
        try:
            await ws.send_text(json.dumps(data))
        except Exception:
            dead.append(ws)
    for ws in dead:
        if ws in ws_clients:
            ws_clients.remove(ws)

# ── REST ENDPOINTS ────────────────────────────────────────────
@app.get("/")
def root():
    return {"message": "Drone Surveillance API running", "docs": "/docs"}

@app.post("/login")
async def login(req: LoginRequest):
    users = load_users()
    if req.username in users and users[req.username] == req.password:
        return {"status": "success", "user": req.username, "token": "mock-jwt-token-2212"}
    raise HTTPException(status_code=401, detail="Invalid credentials")

@app.post("/users/update")
async def update_user(req: UpdateUserRequest):
    users = load_users()
    if req.current_username not in users:
        raise HTTPException(status_code=403, detail="Unauthorized request")
    
    # Remove old username if changed, add new one
    if req.current_username != req.new_username:
        if req.new_username in users:
            raise HTTPException(status_code=400, detail="Username already exists")
        del users[req.current_username]
    
    users[req.new_username] = req.new_password
    save_users(users)
    return {"status": "success", "message": "Credentials updated successfully", "user": req.new_username}

@app.post("/users/add")
async def add_user(req: AddUserRequest):
    users = load_users()
    if req.current_username not in users:
        raise HTTPException(status_code=403, detail="Only authorized users can add members")
    
    if req.new_username in users:
        raise HTTPException(status_code=400, detail="User already exists")
        
    users[req.new_username] = req.new_password
    save_users(users)
    return {"status": "success", "message": f"User {req.new_username} added successfully"}

@app.get("/status")
def get_status():
    return {
        "is_running":    state.is_running,
        "active_tracks": len(state.active_tracks),
        "total_alerts":  len(state.alert_events),
        "stats":         state.session_stats,
        "filter_mode":   state.filter_mode,
        "current_source": state.current_source
    }

@app.post("/settings/filter")
def set_filter(mode: str):
    if mode not in ["human", "vehicle", "pose", "both"]:
        raise HTTPException(status_code=400, detail="Invalid mode")
    state.filter_mode = mode
    if getattr(state, 'detector_ref', None) and hasattr(state.detector_ref, 'set_filter_mode'):
        state.detector_ref.set_filter_mode(mode)
    return {"status": "success", "mode": mode}

@app.post("/pipeline/start")
async def start_pipeline(source: str = "0"):
    # If it's a forensic file, verify it exists
    # Check if it's a network stream (URL)
    is_url = any(source.startswith(p) for p in ["http://", "https://", "rtsp://", "rtmp://"])
    
    if source not in ["0", "1"] and not is_url:
        if not os.path.exists(source):
             # Try searching in drone_surveillance/data if not found
             alt_path = os.path.join("data", os.path.basename(source))
             if os.path.exists(alt_path):
                 source = alt_path
             else:
                 return {"status": "error", "message": f"Forensic file or Stream URL not found: {source}"}

    state.current_source = source
    if engine.running:
        engine.stop()
    success = engine.start(source)
    if success:
        return {"status": "success", "message": f"Pipeline started on {source}"}
    return {"status": "error", "message": "Pipeline failed to start"}

@app.post("/pipeline/stop")
async def stop_pipeline():
    engine.stop()
    state.latest_frame = None
    state.active_tracks = []
    state.alert_events = []
    state.session_stats = {}
    state.is_paused = False
    return {"status": "success", "message": "Pipeline stopped and state cleared"}

@app.post("/pipeline/pause")
async def pause_pipeline():
    engine.pause()
    state.is_paused = True
    return {"status": "success", "message": "Pipeline paused"}

@app.post("/pipeline/resume")
async def resume_pipeline():
    engine.resume()
    state.is_paused = False
    return {"status": "success", "message": "Pipeline resumed"}

@app.get("/pipeline/download")
async def download_video():
    out_path = os.path.join(ROOT, _cfg["video"].get("output_path", "output/surveillance_output.mp4"))
    if not os.path.exists(out_path):
        raise HTTPException(status_code=404, detail="Processed video not found. Ensure analysis has run.")
    return FileResponse(out_path, media_type="video/mp4", filename="surveillance_detection.mp4")

@app.get("/video_feed")
def video_feed():
    def generate():
        while True:
            if state.latest_frame is not None:
                ret, buffer = cv2.imencode('.jpg', state.latest_frame)
                if ret:
                    frame = buffer.tobytes()
                    yield (b'--frame\r\n'
                           b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')
            else:
                # Placeholder frame when offline
                blank_frame = np.zeros((480, 640, 3), dtype=np.uint8)
                cv2.putText(blank_frame, "SYSTEM OFFLINE", (180, 240), 
                            cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
                ret, buffer = cv2.imencode('.jpg', blank_frame)
                frame = buffer.tobytes()
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')
            
            import time
            time.sleep(0.04) 
    return StreamingResponse(generate(), media_type="multipart/x-mixed-replace; boundary=frame")

@app.get("/events")
def get_events(limit: int = 50, threat_level: Optional[str] = None):
    events = state.alert_events
    if threat_level:
        events = [e for e in events if e.get("threat_level") == threat_level.upper()]
    return {"events": events[-limit:], "total": len(state.alert_events)}

# ── WebSocket for live dashboard ──────────────────────────────
@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await ws.accept()
    ws_clients.append(ws)
    try:
        while True:
            await ws.send_text(json.dumps({
                "type": "state_update",
                "active_tracks": len(state.active_tracks),
                "total_alerts":  len(state.alert_events),
                "stats":         state.session_stats,
                "recent_events": state.alert_events[-5:] if state.alert_events else [],
                "filter_mode":   state.filter_mode,
                "is_paused":     state.is_paused
            }))
            await asyncio.sleep(1.0)
    except WebSocketDisconnect:
        ws_clients.remove(ws)

# ── Pipeline Hooks ───────────────────────────────────────────
def update_frame(frame):
    state.latest_frame = frame

def push_alert(event_dict: dict):
    state.alert_events.append(event_dict)
    # Simulate sending to security system
    print(f"[SECURITY SYSTEM] Alert Received: {event_dict['message']}")
    asyncio.create_task(broadcast({"type": "alert", "event": event_dict}))

@app.get("/intro_video")
async def get_intro_video():
    video_path = r"C:\Users\srira\OneDrive\Desktop\drone_surveillance_project\Video_Ready_After_Login_Removal.mp4"
    if not os.path.exists(video_path):
        raise HTTPException(status_code=404, detail="Intro video not found")
    return FileResponse(video_path, media_type="video/mp4")

# ── Upload video file ────────────────────────────────────────
UPLOAD_DIR = os.path.join(ROOT, "data", "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

@app.post("/upload")
def upload_video(file: UploadFile = File(...)):
    """Upload a video file for forensic analysis. Synchronous def for thread-pool handling."""
    allowed_exts = [".mp4", ".avi", ".mkv", ".mov", ".wmv", ".flv", ".webm"]
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in allowed_exts:
        raise HTTPException(status_code=400, detail=f"Unsupported format: {ext}. Allowed: {', '.join(allowed_exts)}")
    
    save_path = os.path.join(UPLOAD_DIR, file.filename)
    print(f"[Backend] Uploading: {file.filename} -> {save_path}")
    with open(save_path, "wb") as f:
        shutil.copyfileobj(file.file, f)
    
    print(f"[Backend] Upload complete: {file.filename}")
    return {"status": "success", "filename": file.filename, "path": save_path, "size": os.path.getsize(save_path)}

# ── System Configuration ─────────────────────────────────────
@app.get("/config")
def get_config():
    """Return system configuration for the Settings page."""
    return {
        "detection": {
            "model": _cfg["detection"]["model"],
            "confidence": _cfg["detection"]["confidence"],
            "iou": _cfg["detection"]["iou"],
            "img_size": _cfg["detection"]["img_size"],
            "filter_mode": _cfg["detection"].get("filter_mode", "both"),
            "classes": _cfg["detection"].get("target_classes", [])
        },
        "tracking": _cfg["tracking"],
        "classification": {
            "classes": _cfg["classification"]["classes"],
            "confidence_threshold": _cfg["classification"]["confidence_threshold"]
        },
        "alerts": {
            "cooldown_seconds": _cfg["alerts"]["cooldown_seconds"],
            "threat_levels": _cfg["alerts"]["threat_levels"]
        },
        "video": _cfg["video"],
        "reporting": _cfg["reporting"],
        "backend": _cfg["backend"]
    }

@app.post("/config/update")
async def update_config(updates: dict):
    """Update configuration values at runtime."""
    try:
        for section, values in updates.items():
            if section in _cfg and isinstance(values, dict):
                _cfg[section].update(values)
        # Save back to file
        with open(CONFIG_PATH, 'w', encoding='utf-8') as f:
            yaml.dump(_cfg, f, default_flow_style=False)
        return {"status": "success", "message": "Configuration updated"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
