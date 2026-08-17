"""
utils/hud.py
Heads-Up Display overlay for the surveillance feed.
Draws system stats, alert panel, and threat summary on each frame.
"""

import cv2
import numpy as np
import time
from typing import List


class SurveillanceHUD:
    """
    Draws a professional surveillance HUD overlay on each video frame.
    Shows: FPS, track count, alert count, threat summary, and recent alerts.
    """

    def __init__(self):
        self.fps_history = []
        self.last_time = time.time()
        self.recent_alerts = []   # (timestamp_str, message, level)

    def update_fps(self):
        now = time.time()
        dt = now - self.last_time
        self.last_time = now
        self.fps_history.append(1.0 / dt if dt > 0 else 0)
        if len(self.fps_history) > 30:
            self.fps_history.pop(0)

    @property
    def fps(self) -> float:
        return sum(self.fps_history) / len(self.fps_history) if self.fps_history else 0

    def add_alert(self, event):
        import datetime
        ts = datetime.datetime.now().strftime("%H:%M:%S")
        msg = f"[{event.threat_level}] ID:{event.track_id} {event.class_name} → {event.status}"
        self.recent_alerts.insert(0, (ts, msg, event.threat_level))
        self.recent_alerts = self.recent_alerts[:5]  # Keep last 5

    def draw(self, frame: np.ndarray, tracks: list,
             total_alerts: int, frame_num: int) -> np.ndarray:
        h, w = frame.shape[:2]
        self.update_fps()

        # ── TOP STATUS BAR ────────────────────────────────────────
        overlay = frame.copy()
        cv2.rectangle(overlay, (0, 0), (w, 38), (13, 27, 42), -1)
        cv2.addWeighted(overlay, 0.85, frame, 0.15, 0, frame)

        # Title
        cv2.putText(frame, "AI DRONE SURVEILLANCE SYSTEM",
                    (10, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 180, 216), 2)

        # FPS indicator
        fps_color = (0, 255, 0) if self.fps >= 20 else (0, 165, 255) if self.fps >= 10 else (0, 0, 255)
        cv2.putText(frame, f"FPS: {self.fps:.1f}",
                    (w - 140, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.55, fps_color, 2)

        # Frame count
        cv2.putText(frame, f"Frame: {frame_num:05d}",
                    (w - 260, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (180, 180, 180), 1)

        # ── BOTTOM INFO PANEL ─────────────────────────────────────
        panel_y = h - 95
        overlay2 = frame.copy()
        cv2.rectangle(overlay2, (0, panel_y), (w, h), (13, 27, 42), -1)
        cv2.addWeighted(overlay2, 0.80, frame, 0.20, 0, frame)

        # Track count
        cv2.putText(frame, f"TRACKS: {len(tracks)}",
                    (10, panel_y + 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 180, 216), 1)

        # Threat status counts
        from collections import Counter
        status_counts = Counter(t.status for t in tracks)
        x_off = 120
        status_colors = {
            "Authorized":   (0, 200, 0),
            "Unauthorized": (0, 0, 255),
            "Suspicious":   (0, 165, 255),
            "Monitoring":   (200, 200, 0),
        }
        for status, count in status_counts.items():
            color = status_colors.get(status, (200, 200, 200))
            label = f"{status}: {count}"
            cv2.putText(frame, label, (x_off, panel_y + 20),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.45, color, 1)
            x_off += len(label) * 7 + 15

        # Alerts count
        alert_color = (0, 0, 255) if total_alerts > 0 else (0, 200, 0)
        cv2.putText(frame, f"TOTAL ALERTS: {total_alerts}",
                    (10, panel_y + 42), cv2.FONT_HERSHEY_SIMPLEX, 0.5, alert_color, 1)

        # Recent alerts ticker
        level_colors_bgr = {"CRITICAL": (0, 0, 211), "HIGH": (0, 81, 230),
                             "MEDIUM": (192, 101, 21), "LOW": (50, 125, 46)}
        for i, (ts, msg, level) in enumerate(self.recent_alerts[:3]):
            y = panel_y + 62 + i * 12
            col = level_colors_bgr.get(level, (180, 180, 180))
            cv2.putText(frame, f"{ts} {msg}", (10, y),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.35, col, 1)

        # ── CORNER BRACKETS (surveillance aesthetic) ──────────────
        blen, bthick, bcol = 20, 2, (0, 180, 216)
        corners = [(10, 45), (w - 10, 45), (10, panel_y - 5), (w - 10, panel_y - 5)]
        signs   = [(1, 1), (-1, 1), (1, -1), (-1, -1)]
        for (cx, cy), (sx, sy) in zip(corners, signs):
            cv2.line(frame, (cx, cy), (cx + sx * blen, cy), bcol, bthick)
            cv2.line(frame, (cx, cy), (cx, cy + sy * blen), bcol, bthick)

        return frame
