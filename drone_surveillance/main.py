"""
main.py
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
AI-Powered Drone Surveillance System — Main Pipeline
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Runs the full detection → tracking → classification →
alert → reporting pipeline on a video file or webcam feed.

Usage:
    python main.py                            # Use source from config.yaml
    python main.py --source path/to/video.mp4
    python main.py --source 0                 # Webcam
    python main.py --source path/to/video.mp4 --no-display  # Headless
    python main.py --source path/to/video.mp4 --model yolov8m.pt
"""

import cv2
import time
import argparse
import yaml
import os
import sys
from pathlib import Path

# ─── Path setup ────────────────────────────────────────────
ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))

from detection.detector import DroneDetector
from detection.pose_detector import DronePoseDetector
from tracking.tracker import SurveillanceTracker
from classification.classifier import ObjectClassifier
from classification.action_classifier import ActionClassifier
from nav_system.navigation import DroneNavigator
from alerts.alert_engine import AlertEngine
from reporting.report_generator import generate_report
from utils.hud import SurveillanceHUD


def parse_args():
    p = argparse.ArgumentParser(description="AI Drone Surveillance Pipeline — Aligned with Research Paper")
    p.add_argument("--source",     default=None,
                   help="Video path or webcam index (overrides config)")
    p.add_argument("--model",      default=None,
                   help="YOLOv8 model (e.g. yolov8x.pt)")
    p.add_argument("--no-display", action="store_true",
                   help="Run without GUI")
    p.add_argument("--config",     default=str(ROOT / "configs" / "config.yaml"),
                   help="Path to config file")
    p.add_argument("--save",       action="store_true")
    return p.parse_args()


def main():
    args = parse_args()

    # ── Load config ─────────────────────────────────────────
    with open(args.config, encoding='utf-8') as f:
        cfg = yaml.safe_load(f)

    video_source = args.source or cfg["video"]["source"]
    try:
        video_source = int(video_source)
    except (ValueError, TypeError):
        pass

    display = cfg["video"].get("display", True) and not args.no_display
    save    = args.save or cfg["video"].get("save_output", False)

    # ── Initialise modules ──────────────────────────────────
    from backend.app import state, update_frame, push_alert

    detector   = DroneDetector(args.config)
    pose_det   = DronePoseDetector(args.config)
    tracker    = SurveillanceTracker(args.config)
    classifier = ObjectClassifier(args.config)
    action_clf = ActionClassifier(args.config)
    navigator  = DroneNavigator(args.config)
    alerter    = AlertEngine(args.config)
    hud        = SurveillanceHUD()

    state.detector_ref = detector
    state.is_running = True

    # ── Open video source ───────────────────────────────────
    cap = cv2.VideoCapture(video_source)
    if not cap.isOpened():
        print(f"[Main] ERROR: Cannot open source '{video_source}'")
        sys.exit(1)

    frame_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    frame_h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps_src = cap.get(cv2.CAP_PROP_FPS) or 25

    # ── Video writer ────────────────────────────────────────
    writer = None
    if save:
        out_path = cfg["video"].get("output_path", "output/surveillance_output.mp4")
        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        writer = cv2.VideoWriter(out_path, fourcc, fps_src, (frame_w, frame_h))

    # ── Pipeline stats ──────────────────────────────────────
    frame_num       = 0
    total_dets      = 0
    total_tracks    = 0
    start_time      = time.time()
    session_alerts  = []

    # ── Alert callbacks ─────────────────────────────────────
    def alert_cb(ev):
        hud.add_alert(ev)
        push_alert(vars(ev))

    alerter.register_callback(alert_cb)

    print("\n[Main] Aligned Pipeline running. Press 'q' to quit.\n")

    # ── MAIN LOOP ───────────────────────────────────────────
    while True:
        ret, frame = cap.read()
        if not ret: break

        frame_num += 1

        # 1. DETECTION
        detections = detector.detect(frame)
        total_dets += len(detections)

        # 2. POSE ESTIMATION (for humans)
        human_bboxes = [d.bbox for d in detections if "person" in d.class_name or "intruder" in d.class_name]
        keypoints_list = pose_det.extract_keypoints(frame, human_bboxes)

        # 3. TRACKING
        tracks = tracker.update(detections, frame, human_bboxes, keypoints_list)
        total_tracks = max(total_tracks, len(tracker.tracks))

        # 4. CLASSIFICATION & ACTION RECOGNITION
        if frame_num % 5 == 0:
            tracks = classifier.classify_tracks(frame, tracks)
            for t in tracks:
                if t.pose_history:
                    t.pose_action = action_clf.classify(list(t.pose_history))

        # 5. NAVIGATION SIMULATION
        nav_state = navigator.update()
        state.nav_data = nav_state # Sync to frontend

        # 6. ALERTS
        new_events = alerter.process_tracks(tracks, frame_num)
        # Add pose action to event for reporting
        for ev in new_events:
            for t in tracks:
                if t.track_id == ev.track_id:
                    ev.pose_action = t.pose_action
        session_alerts.extend(new_events)

        # 7. VISUALISATION
        frame_hud = tracker.draw(frame, tracks)
        # Draw skeletons for active tracks
        for t in tracks:
            if t.pose_history and t.pose_history[-1] is not None:
                frame_hud = pose_det.draw_skeleton(frame_hud, t.pose_history[-1])
        
        frame_hud = hud.draw(frame_hud, tracks, alerter.total_events, frame_num)

        # Sync to MJPEG
        update_frame(frame_hud)
        state.active_tracks = [vars(t) for t in tracks]
        state.session_stats = {
            "total_detections": total_dets,
            "max_tracks": total_tracks,
            "fps": frame_num / (time.time() - start_time) if frame_num > 0 else 0,
            "nav": nav_state
        }

        if display:
            cv2.imshow("Drone Surveillance (Aligned)", frame_hud)
            if cv2.waitKey(1) & 0xFF == ord("q"): break

        if writer: writer.write(frame_hud)

    # ── CLEANUP & REPORT ─────────────────────────────────────
    cap.release()
    if writer: writer.release()
    if display: cv2.destroyAllWindows()

    if cfg["reporting"].get("auto_generate", True) and session_alerts:
        report_path = os.path.join(cfg["reporting"]["output_dir"], f"incident_report_{int(time.time())}.pdf")
        generate_report(
            events=session_alerts,
            session_stats={
                "duration_s": time.time() - start_time,
                "total_frames": frame_num,
                "fps": frame_num / (time.time() - start_time) if frame_num > 0 else 0,
                "video_source": str(video_source),
                "total_detections": total_dets,
                "total_tracks": total_tracks,
            },
            output_path=report_path
        )

    print("\n[Main] Session Complete.")


if __name__ == "__main__":
    main()


if __name__ == "__main__":
    main()
