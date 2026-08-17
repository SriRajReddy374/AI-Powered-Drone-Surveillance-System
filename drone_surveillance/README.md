# AI-Powered Drone Surveillance System
**B.Tech Project | VFSTR | Dept. of Advanced CS & Engineering**  
Team: A Sriraj Reddy · Y Revanth · M Sai Bhargava | Guide: Dr. Amar Jukuntla

---

## What This System Does

```
Video Input (VisDrone aerial footage or webcam)
      ↓
 YOLOv8 Detection  →  Detect people/vehicles in 12 classes
      ↓
 DeepSORT Tracker  →  Track each object across frames with unique ID
      ↓
 ResNet-50 Classifier  →  Label each track: Authorized / Unauthorized / Suspicious
      ↓
 Alert Engine  →  Fire console/email/SMS alerts for threats
      ↓
 HUD Overlay  →  Real-time display with track info and alerts
      ↓
 PDF Report  →  Auto-generated forensic report at session end
```

---

## Hardware Requirements

| Component | Minimum | Yours |
|-----------|---------|-------|
| GPU | GTX 1060 | RTX 3050 ✅ |
| VRAM | 4 GB | 4 GB ✅ |
| RAM | 8 GB | - |
| Storage | 10 GB | - |
| CUDA | 11.0+ | 11.8 ✅ |

---

## Step-by-Step Setup

### Step 1 — Clone / navigate to project
```bash
cd drone_surveillance
```

### Step 2 — Run setup (creates virtualenv + installs everything)
```bash
bash setup.sh
```

### Step 3 — Activate environment
```bash
# Linux / Mac:
source venv/bin/activate

# Windows:
venv\Scripts\activate
```

### Step 4 — Download test data (VisDrone)
Download any video from VisDrone2019 dataset:
- **Option A (Easy):** Download from https://github.com/VisDrone/VisDrone-Dataset
  - Go to "Task 1: Object Detection in Images" or "Task 4: Multi-Object Tracking"
  - Download any `.avi` or `.mp4` file from the test set
  - Place it in the `data/` folder

- **Option B (Quick test):** Use your webcam (index 0)

### Step 5 — Run the system
```bash
# On VisDrone video:
python main.py --source data/uav0000013_00000_v.avi

# On webcam:
python main.py --source 0

# Save output video:
python main.py --source data/video.mp4 --save

# Better model (needs ~6GB VRAM for yolov8x, yolov8m is fine on 4GB):
python main.py --source data/video.mp4 --model yolov8m.pt
```

### Keyboard Controls (while running)
| Key | Action |
|-----|--------|
| `q` | Quit |
| `s` | Save screenshot |

---

## Project File Structure

```
drone_surveillance/
├── main.py                    ← ENTRY POINT — run this
├── configs/
│   └── config.yaml            ← All settings (model, thresholds, alerts, zones)
├── detection/
│   └── detector.py            ← YOLOv8 wrapper (Phase 1)
├── tracking/
│   └── tracker.py             ← DeepSORT tracker (Phase 1)
├── classification/
│   ├── classifier.py          ← Rule-based + ResNet-50 (Phase 2)
│   └── train_classifier.py    ← Training script (Phase 2)
├── alerts/
│   └── alert_engine.py        ← Email/SMS/console alerts (Phase 2)
├── reporting/
│   └── report_generator.py    ← Auto PDF reports (Phase 3)
├── backend/
│   └── app.py                 ← FastAPI REST + WebSocket (Phase 3)
├── frontend/                  ← React dashboard (Phase 4)
├── utils/
│   └── hud.py                 ← HUD overlay renderer
├── models/                    ← Saved model weights go here
├── data/                      ← Put video files here
├── output/                    ← Output videos + PDF reports
├── logs/                      ← SQLite event database
└── requirements.txt
```

---

## Phase Roadmap

### ✅ Phase 1 — Core Pipeline (DONE — run it now)
- YOLOv8 detection on VisDrone/webcam footage
- DeepSORT multi-object tracking with trajectory lines
- Rule-based classification (Authorized/Unauthorized/Suspicious)
- HUD overlay with FPS, track count, alert panel
- Console alerts + auto PDF report

### 🔲 Phase 2 — Neural Classifier + Real Alerts
- Collect and label training data from VisDrone
- Fine-tune ResNet-50 with 3-class head
- Enable email alerts (fill in config.yaml)
- Optional: Twilio SMS alerts

### 🔲 Phase 3 — Backend + Database
- `uvicorn backend.app:app` serves REST API
- SQLite event log (auto-created in `logs/events.db`)
- PDF report download via `/report/latest`

### 🔲 Phase 4 — React Dashboard
- Live video feed via WebSocket
- Track list panel + threat map
- Alert history with filtering

### 🔲 Phase 5 — Pose Threat Detection
- YOLOv8-Pose for 17-keypoint detection
- TCN temporal classifier for 8 threat postures
- Pre-boundary alerts

---

## Configuring Alerts (config.yaml)

```yaml
alerts:
  email:
    enabled: true                     # Change to true
    smtp_host: "smtp.gmail.com"
    smtp_port: 587
    sender: "your@gmail.com"
    password: "your_app_password"     # Gmail → App Passwords
    recipient: "alert@email.com"

  sms:
    enabled: true                     # Requires Twilio account
    account_sid: "ACxxxx"
    auth_token:  "xxxx"
    from_number: "+1XXXXXXXXXX"
    to_number:   "+91XXXXXXXXXX"
```

---

## Changing Detection Model

Edit `configs/config.yaml`:
```yaml
detection:
  model: "yolov8n.pt"    # nano  — fastest, for testing
  # model: "yolov8s.pt"  # small — good balance
  # model: "yolov8m.pt"  # medium — best for RTX 3050
  # model: "yolov8x.pt"  # extra — use only if 8GB+ VRAM
```
Models auto-download from Ultralytics on first run.

---

## Expected Output

When running, you should see:
1. **OpenCV window** — live video with coloured bounding boxes, track IDs, trajectory lines
2. **HUD overlay** — FPS, track count, alert count at top and bottom
3. **Console alerts** — coloured terminal output for each threat event
4. **PDF report** — saved to `output/reports/` at end of session

---

## Common Issues

| Issue | Fix |
|-------|-----|
| `CUDA out of memory` | Switch to `yolov8n.pt` in config |
| `Cannot open source` | Check video path, use `--source 0` for webcam |
| `ModuleNotFoundError` | Run `pip install -r requirements.txt` |
| Window doesn't appear | Add `--save` to save video instead |
| DeepSort install fails | `pip install deep-sort-realtime` |
