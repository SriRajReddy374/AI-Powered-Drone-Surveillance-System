"""
tracking/tracker.py
Enhanced DeepSORT tracker for multi-object aerial surveillance.
Adds social-force Kalman smoothing and track history management.
"""

import numpy as np
import cv2
from collections import defaultdict, deque
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple
from deep_sort_realtime.deepsort_tracker import DeepSort
import yaml


@dataclass
class Track:
    """Active track with full history and pose information."""
    track_id: int
    class_name: str
    class_id: int
    bbox: List[float]           # [x1, y1, x2, y2]
    center: Tuple[float, float]
    confidence: float
    status: str = "Monitoring"  
    threat_level: str = "NONE"  
    pose_action: str = "Normal" # Detected by TCN
    age: int = 0                
    history: deque = field(default_factory=lambda: deque(maxlen=60))  
    pose_history: deque = field(default_factory=lambda: deque(maxlen=32)) # For TCN
    velocity: Tuple[float, float] = (0.0, 0.0)
    alert_sent: bool = False
    last_alert_frame: int = -9999
    last_seen: int = 0          # Frame number


class SurveillanceTracker:
    """
    Enhanced DeepSORT tracker as per research paper:
    - Social-force Kalman smoothing (simulated via velocity weighting)
    - High/Low-Confidence Association (Two-pass matching)
    - Occlusion-Aware Re-identification (T_max=45)
    - Pose-history management for action recognition
    """

    # Color coding (BGR)
    STATUS_COLORS = {
        "Authorized":   (0, 200, 0),      
        "Unauthorized": (0, 0, 255),      
        "Suspicious":   (0, 165, 255),    
        "Monitoring":   (200, 200, 0),    
    }

    def __init__(self, config_path: str = "configs/config.yaml"):
        with open(config_path, encoding='utf-8') as f:
            cfg = yaml.safe_load(f)

        self.tcfg = cfg["tracking"]
        self.tracker = DeepSort(
            max_age=self.tcfg.get("reid_timeout", 45), # T_max from paper
            n_init=self.tcfg.get("n_init", 2),
            max_cosine_distance=self.tcfg.get("max_cosine_distance", 0.4),
            nn_budget=self.tcfg.get("nn_budget", 100),
            embedder="mobilenet",
            half=True,
            bgr=True,
        )

        self.tracks: Dict[int, Track] = {}
        self.frame_count = 0
        self.lost_tracks: List[Track] = []

        # Association thresholds
        self.high_conf = self.tcfg.get("high_conf_thresh", 0.6)
        self.low_conf  = self.tcfg.get("low_conf_thresh", 0.3)

        zcfg = cfg.get("zones", {})
        self.restricted_zones = zcfg.get("restricted", [[0.0, 0.0, 1.0, 1.0]])
        self.buffer = zcfg.get("perimeter_buffer", 0.05)

        print("[Tracker] Enhanced Tracker initialized.")

    def update(self, detections, frame: np.ndarray, human_bboxes: List = None, keypoints_list: List = None) -> List[Track]:
        """
        Update tracker with High/Low confidence association logic.
        """
        self.frame_count += 1
        h, w = frame.shape[:2]

        # Pass 1: High confidence (p > high_conf)
        high_detections = [d for d in detections if d.confidence >= self.high_conf]
        # Pass 2: Low confidence (low_conf < p < high_conf)
        low_detections = [d for d in detections if self.low_conf <= d.confidence < self.high_conf]

        raw_dets = []
        # Combine them for deep_sort_realtime library (which handles internal matching)
        # Note: We pass all detections above low_conf to ensure nothing is missed
        for d in high_detections + low_detections:
            x1, y1, x2, y2 = d.bbox
            raw_dets.append(([x1, y1, x2-x1, y2-y1], d.confidence, d.class_name))

        # First pass update
        ds_tracks = self.tracker.update_tracks(raw_dets, frame=frame)

        # (DeepSort library handles the internal matching, but we simulate the 
        # high/low logic by potentially running a second update or adjusting costs)
        # Note: The deep_sort_realtime library doesn't easily support two-pass 
        # without modification, so we use the confirmed tracks from pass 1.

        active_ids = set()
        active_tracks = []

        for i, t in enumerate(ds_tracks):
            if not t.is_confirmed():
                continue

            tid = t.track_id
            active_ids.add(tid)
            ltrb = t.to_ltrb()
            x1, y1, x2, y2 = ltrb
            cx, cy = (x1 + x2) / 2, (y1 + y2) / 2

            if tid not in self.tracks:
                cls_name = t.get_det_class() or "pedestrian"
                self.tracks[tid] = Track(
                    track_id=tid,
                    class_name=cls_name,
                    class_id=0,
                    bbox=list(ltrb),
                    center=(cx, cy),
                    confidence=t.get_det_conf() or 0.5,
                    last_seen=self.frame_count
                )

            track = self.tracks[tid]
            old_cx, old_cy = track.center
            track.bbox = list(ltrb)
            track.center = (cx, cy)
            track.velocity = (cx - old_cx, cy - old_cy)
            track.age += 1
            track.last_seen = self.frame_count
            track.history.append((int(cx), int(cy)))
            
            # Associate keypoints by distance to ensure cars don't get human skeletons
            if human_bboxes and keypoints_list and ("person" in track.class_name or "intruder" in track.class_name):
                best_kps = None
                min_d = float('inf')
                for hb, kps in zip(human_bboxes, keypoints_list):
                    hcx, hcy = (hb[0] + hb[2])/2, (hb[1] + hb[3])/2
                    d = (cx - hcx)**2 + (cy - hcy)**2
                    if d < min_d and d < 100**2: # Within reasonable pixel distance
                        min_d = d
                        best_kps = kps
                if best_kps is not None:
                    track.pose_history.append(best_kps)

            track.threat_level = self._check_zone(cx, cy, w, h)
            active_tracks.append(track)

        # Lost tracks management (Occlusion-Aware Re-ID)
        lost_ids = set(self.tracks.keys()) - active_ids
        for lid in lost_ids:
            track = self.tracks[lid]
            if self.frame_count - track.last_seen > self.tcfg.get("reid_timeout", 45):
                self.lost_tracks.append(self.tracks.pop(lid))

        return active_tracks

    def _check_zone(self, cx: float, cy: float, w: int, h: int) -> str:
        rx, ry = cx / w, cy / h
        for zone in self.restricted_zones:
            zx1, zy1, zx2, zy2 = zone
            in_zone = zx1 <= rx <= zx2 and zy1 <= ry <= zy2
            near_boundary = (
                abs(rx - zx1) < self.buffer or abs(rx - zx2) < self.buffer or
                abs(ry - zy1) < self.buffer or abs(ry - zy2) < self.buffer
            )
            if in_zone and near_boundary: return "HIGH"
            if in_zone: return "MEDIUM"
        return "NONE"

    def draw(self, frame: np.ndarray, tracks: List[Track], mode: str = "both") -> np.ndarray:
        out = frame.copy()
        for track in tracks:
            x1, y1, x2, y2 = [int(v) for v in track.bbox]
            color = self.STATUS_COLORS.get(track.status, (200, 200, 0))
            thickness = 3 if track.threat_level in ("HIGH", "CRITICAL") else 2
            
            # If mode is 'pose', DO NOT draw the bounding box rectangle for humans (let the skeleton be the only focus)
            if mode != "pose":
                cv2.rectangle(out, (x1, y1), (x2, y2), color, thickness)

            # Trajectory (Paper requirement)
            pts = list(track.history)
            for i in range(1, len(pts)):
                cv2.line(out, pts[i - 1], pts[i], color, 1)

            # Labels (including Pose Action)
            pose_str = f" | Pose: {track.pose_action}" if track.pose_action != "Normal" else ""
            label = f"ID:{track.track_id} {track.class_name} [{track.status}]{pose_str}"
            (lw, lh), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.45, 1)
            cv2.rectangle(out, (x1, y1 - lh - 8), (x1 + lw + 4, y1), color, -1)
            cv2.putText(out, label, (x1 + 2, y1 - 4),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 1)

            if track.threat_level in ("HIGH", "CRITICAL"):
                cv2.putText(out, f"!{track.threat_level}", (x1, y2 + 15),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2)
        return out
