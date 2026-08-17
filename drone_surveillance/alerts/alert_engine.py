"""
alerts/alert_engine.py
Alert engine: detects threat events from tracks and fires email/SMS/console alerts.
Includes cooldown management to prevent alert spam.
"""

import time
import smtplib
import asyncio
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Callable
from datetime import datetime
import yaml


@dataclass
class AlertEvent:
    """A single alert event."""
    timestamp: str
    track_id: int
    class_name: str
    status: str
    threat_level: str
    location: tuple         # (cx, cy) in pixels
    confidence: float
    frame_number: int
    message: str = ""

    def __post_init__(self):
        tl = self.threat_level
        self.message = (
            f"[{self.threat_level}] Track #{self.track_id} ({self.class_name}) "
            f"classified as {self.status} | Confidence: {self.confidence:.0%} "
            f"| Frame: {self.frame_number} | Location: {self.location}"
        )


class AlertEngine:
    """
    Monitors active tracks and fires alerts based on threat level + status.
    Supports: console logging, email, SMS (Twilio), and callback hooks.
    """

    def __init__(self, config_path: str = "configs/config.yaml"):
        with open(config_path, encoding='utf-8') as f:
            cfg = yaml.safe_load(f)

        self.acfg = cfg["alerts"]
        self.cooldown = self.acfg.get("cooldown_seconds", 10)
        self.threat_rules = self.acfg.get("threat_levels", {})

        # Track → last alert time
        self._last_alert: Dict[int, float] = {}
        self.event_log: List[AlertEvent] = []

        # External callbacks (e.g. WebSocket broadcast)
        self._callbacks: List[Callable] = []

        email_cfg = self.acfg.get("email", {})
        sms_cfg   = self.acfg.get("sms", {})
        self.email_enabled = email_cfg.get("enabled", False)
        self.sms_enabled   = sms_cfg.get("enabled", False)
        self._email_cfg = email_cfg
        self._sms_cfg   = sms_cfg

        print(f"[AlertEngine] Ready | Email: {self.email_enabled} | SMS: {self.sms_enabled}")

    def register_callback(self, fn: Callable):
        """Register a callback fired on every alert (e.g. for WebSocket push)."""
        self._callbacks.append(fn)

    def process_tracks(self, tracks: list, frame_number: int) -> List[AlertEvent]:
        """
        Evaluate all tracks and fire alerts where needed.
        Returns list of new AlertEvents generated this frame.
        """
        new_events = []
        now = time.time()

        for track in tracks:
            # Determine if this warrants an alert
            threat_level = self._resolve_threat(track.status, track.confidence, track.pose_action)
            if threat_level == "NONE":
                continue

            # Cooldown check - bypass if Priority-1 (Weapon carrying)
            is_priority_1 = track.pose_action in ["weapon-carrying", "missile-carrying"]
            last = self._last_alert.get(track.track_id, 0)
            if not is_priority_1 and now - last < self.cooldown:
                continue

            msg_suffix = f" | Posture: {track.pose_action}" if track.pose_action != "Normal" else ""
            event = AlertEvent(
                timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                track_id=track.track_id,
                class_name=track.class_name,
                status=track.status,
                threat_level=threat_level,
                location=tuple(int(v) for v in track.center),
                confidence=track.confidence,
                frame_number=frame_number,
                message=f"[{threat_level}] Track #{track.track_id} ({track.class_name}) "
                        f"classified as {track.status}{msg_suffix}"
            )

            self._last_alert[track.track_id] = now
            self.event_log.append(event)
            new_events.append(event)

            # Fire alerts
            self._console_alert(event)
            if self.email_enabled: self._send_email(event)
            if self.sms_enabled: self._send_sms(event)

            for cb in self._callbacks:
                try: cb(event)
                except Exception: pass

        return new_events

    def _resolve_threat(self, status: str, confidence: float, posture: str) -> str:
        """Map (status, confidence, posture) → threat level string."""
        for level, rule in self.threat_rules.items():
            # Check posture match (Paper: Weapon/Missile bypass)
            if posture in rule.get("actions", []):
                return level
            
            # Check status match
            if status in rule.get("classes", []) and confidence >= rule.get("min_confidence", 0):
                return level
        return "NONE"

    def _console_alert(self, event: AlertEvent):
        colors = {"CRITICAL": "\033[91m", "HIGH": "\033[93m", "MEDIUM": "\033[94m"}
        reset = "\033[0m"
        c = colors.get(event.threat_level, "")
        print(f"{c}[ALERT] {event.message}{reset}")

    def _send_email(self, event: AlertEvent):
        try:
            cfg = self._email_cfg
            msg = MIMEMultipart()
            msg["From"]    = cfg["sender"]
            msg["To"]      = cfg["recipient"]
            msg["Subject"] = f"[{event.threat_level}] Surveillance Alert — Track #{event.track_id}"
            body = (
                f"Drone Surveillance System Alert\n"
                f"{'='*40}\n"
                f"Timestamp : {event.timestamp}\n"
                f"Track ID  : {event.track_id}\n"
                f"Class     : {event.class_name}\n"
                f"Status    : {event.status}\n"
                f"Threat    : {event.threat_level}\n"
                f"Confidence: {event.confidence:.1%}\n"
                f"Location  : {event.location}\n"
                f"Frame     : {event.frame_number}\n"
            )
            msg.attach(MIMEText(body, "plain"))
            with smtplib.SMTP(cfg["smtp_host"], cfg["smtp_port"]) as server:
                server.starttls()
                server.login(cfg["sender"], cfg["password"])
                server.send_message(msg)
        except Exception as e:
            print(f"[AlertEngine] Email error: {e}")

    def _send_sms(self, event: AlertEvent):
        try:
            from twilio.rest import Client
            cfg = self._sms_cfg
            client = Client(cfg["account_sid"], cfg["auth_token"])
            client.messages.create(
                body=f"DRONE ALERT [{event.threat_level}] Track#{event.track_id} "
                     f"({event.class_name}) = {event.status} @ {event.timestamp}",
                from_=cfg["from_number"],
                to=cfg["to_number"]
            )
        except Exception as e:
            print(f"[AlertEngine] SMS error: {e}")

    @property
    def total_events(self) -> int:
        return len(self.event_log)

    def summary(self) -> Dict:
        from collections import Counter
        levels = Counter(e.threat_level for e in self.event_log)
        return {"total": self.total_events, "by_level": dict(levels)}
