import cv2
import time
import yaml
import os
import threading
from pathlib import Path
from detection.detector import DroneDetector
from detection.pose_detector import DronePoseDetector
from tracking.tracker import SurveillanceTracker
from classification.classifier import ObjectClassifier
from classification.action_classifier import ActionClassifier
from nav_system.navigation import DroneNavigator
from alerts.alert_engine import AlertEngine
from reporting.report_generator import generate_report
from utils.hud import SurveillanceHUD

try:
    import yt_dlp
    HAS_YTDLP = True
except ImportError:
    HAS_YTDLP = False

class SurveillanceEngine:
    def __init__(self, config_path, state_ref, push_alert_func, update_frame_func):
        self.config_path = config_path
        self.state = state_ref
        self.push_alert = push_alert_func
        self.update_frame = update_frame_func
        self.running = False
        self.paused = False
        self.thread = None
        self.source = None
        self.root = Path(config_path).parent.parent

    def start(self, source=0):
        if self.running:
            return False
        
        self.source = source
        self.running = True
        self.paused = False
        self.thread = threading.Thread(target=self._run_loop, daemon=True)
        self.thread.start()
        return True

    def pause(self):
        self.paused = True
        return True

    def resume(self):
        self.paused = False
        return True

    def stop(self):
        self.running = False
        self.paused = False
        if self.thread:
            self.thread.join(timeout=2.0)
        self.state.is_running = False

    def _run_loop(self):
        with open(self.config_path, encoding='utf-8') as f:
            cfg = yaml.safe_load(f)

        detector   = DroneDetector(self.config_path)
        pose_det   = DronePoseDetector(self.config_path)
        tracker    = SurveillanceTracker(self.config_path)
        classifier = ObjectClassifier(self.config_path)
        action_clf = ActionClassifier(self.config_path)
        navigator  = DroneNavigator(self.config_path)
        alerter    = AlertEngine(self.config_path)
        hud        = SurveillanceHUD()

        self.state.detector_ref = detector
        self.state.is_running = True

        # Video source
        video_source = self.source
        
        if isinstance(video_source, str) and ("youtube.com" in video_source or "youtu.be" in video_source):
            if HAS_YTDLP:
                try:
                    ydl_opts = {"format": "best[ext=mp4]/best", "quiet": True}
                    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                        info = ydl.extract_info(video_source, download=False)
                        video_source = info["url"]
                except Exception as e:
                    print(f"[Engine] YouTube Extraction Error: {e}")
            else:
                print("[Engine] ERROR: yt-dlp not installed.")
        
        try:
            video_source = int(video_source)
        except (ValueError, TypeError):
            pass

        # On Windows, DSHOW backend often fails; try MSMF first for integer indices,
        # then fall back to default (which works per camera scan).
        cap = None
        if isinstance(video_source, int):
            for backend in [cv2.CAP_DSHOW, cv2.CAP_MSMF, cv2.CAP_ANY]:
                cap = cv2.VideoCapture(video_source, backend)
                if cap.isOpened():
                    ret, _ = cap.read()
                    if ret:
                        break
                    cap.release()
                    cap = None
        
        if cap is None or not cap.isOpened():
            cap = cv2.VideoCapture(video_source)

        if not cap.isOpened():
            print(f"[Engine] ERROR: Cannot open video source: {video_source}")
            self.running = False
            self.state.is_running = False
            return

        frame_w = 854 # Standardize to 480p width
        frame_h = 480 # Standardize to 480p height
        fps_src = cap.get(cv2.CAP_PROP_FPS) or 25

        writer = None
        if cfg["video"].get("save_output", True) and not isinstance(video_source, int):
            out_path = os.path.join(self.root, cfg["video"].get("output_path", "output/surveillance_output.mp4"))
            os.makedirs(os.path.dirname(out_path), exist_ok=True)
            fourcc = cv2.VideoWriter_fourcc(*"mp4v")
            writer = cv2.VideoWriter(out_path, fourcc, fps_src, (frame_w, frame_h))

        def alert_cb(ev):
            hud.add_alert(ev)
            self.push_alert(vars(ev))

        alerter.register_callback(alert_cb)

        frame_num = 0
        total_dets = 0
        total_tracks = 0
        start_time = time.time()
        session_alerts = []

        while self.running:
            if self.paused:
                time.sleep(0.1)
                continue

            ret, frame = cap.read()
            if not ret: break

            # Optimization: Downscale to 480p (854x480) for massive rendering & I/O speedup
            frame = cv2.resize(frame, (854, 480))

            frame_num += 1

            # 1. AI Pipeline (Frame Skipping for massive FPS boost)
            if frame_num % 3 == 0 or frame_num == 1:
                detections = detector.detect(frame)
                total_dets += len(detections)
                
                human_bboxes = [d.bbox for d in detections if "person" in d.class_name or "intruder" in d.class_name]
                keypoints_list = pose_det.extract_keypoints(frame, human_bboxes)

                tracks = tracker.update(detections, frame, human_bboxes, keypoints_list)
                total_tracks = max(total_tracks, len(tracker.tracks))

                if frame_num % 6 == 0:
                    tracks = classifier.classify_tracks(frame, tracks)
                    for t in tracks:
                        if t.pose_history:
                            t.pose_action = action_clf.classify(list(t.pose_history))

                # Alerts
                new_events = alerter.process_tracks(tracks, frame_num)
                for ev in new_events:
                    for t in tracks:
                        if t.track_id == ev.track_id:
                            ev.pose_action = t.pose_action
                session_alerts.extend(new_events)
                
                self.last_tracks = tracks
            else:
                # Use last known tracks to keep video rendering smooth at high FPS
                tracks = getattr(self, 'last_tracks', [])

            # 2. Navigation
            nav_state = navigator.update()
            self.state.nav_data = nav_state

            # 4. Filter for HUD Display
            display_tracks = []
            mode = getattr(self.state, 'filter_mode', 'both')
            for t in tracks:
                if mode == "human" and "intruder" not in t.class_name and "personnel" not in t.class_name and "person" not in t.class_name:
                    continue
                if mode == "vehicle" and "vehicle" not in t.class_name and "drone" not in t.class_name:
                    continue
                if mode == "pose" and (not t.pose_history or t.pose_history[-1] is None):
                    continue
                display_tracks.append(t)

            frame_hud = tracker.draw(frame, display_tracks, mode)
            
            # Draw skeletons ONLY if mode is 'pose' or 'both'
            if mode in ['pose', 'both']:
                for t in display_tracks:
                    if t.pose_history and t.pose_history[-1] is not None:
                        frame_hud = pose_det.draw_skeleton(frame_hud, t.pose_history[-1])
            frame_hud = hud.draw(frame_hud, display_tracks, alerter.total_events, frame_num)

            if writer: writer.write(frame_hud)

            # 5. Sync to backend
            self.update_frame(frame_hud)
            self.state.active_tracks = [vars(t) for t in tracks]
            self.state.session_stats = {
                "total_detections": total_dets,
                "max_tracks": total_tracks,
                "fps": frame_num / (time.time() - start_time) if frame_num > 0 else 0,
                "nav": nav_state
            }

        cap.release()
        if writer: writer.release()
            
        self.state.is_running = False
        self.running = False

        if cfg["reporting"].get("auto_generate", True) and session_alerts:
            report_path = os.path.join(self.root, cfg["reporting"]["output_dir"], f"incident_report_{int(time.time())}.pdf")
            generate_report(
                events=session_alerts,
                session_stats={
                    "duration_s": time.time() - start_time,
                    "total_frames": frame_num,
                    "video_source": str(video_source),
                    "total_detections": total_dets,
                    "total_tracks": total_tracks,
                },
                output_path=report_path
            )
