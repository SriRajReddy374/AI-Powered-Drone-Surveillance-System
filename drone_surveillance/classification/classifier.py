"""
classification/classifier.py
Two-stage classifier: rule-based (works immediately) + ResNet-50 (after training).
Classifies each tracked object as: Authorized / Unauthorized / Suspicious
"""

import cv2
import numpy as np
import torch
import torch.nn as nn
import torchvision.transforms as T
from torchvision import models
from typing import List, Dict, Optional
import yaml
import os


class RuleBasedClassifier:
    """
    Instant classifier using domain rules — no training required.
    Used while the neural classifier is not yet trained.

    Rules for restricted area surveillance:
    - Pedestrians/people in frame → Suspicious (unauthorized persons)
    - Vehicles on expected routes → Authorized
    - Stationary vehicles in restricted zone → Unauthorized
    - Fast-moving objects toward boundary → High priority
    """

    # Objects that are always suspicious in restricted areas (synonyms for humans)
    SUSPICIOUS_CLASSES = {"pedestrian", "people", "person", "human"}

    # Vehicles to monitor (synonyms across datasets)
    VEHICLE_CLASSES = {
        "car", "van", "truck", "bus", "motor", "motorcycle",
        "tricycle", "awning-tricycle", "bicycle", "cycle"
    }

    def classify(self, class_name: str, velocity: tuple, threat_zone: str,
                 age: int, area: float) -> tuple:
        """
        Returns (status, confidence).
        status: Authorized / Unauthorized / Suspicious
        """
        vx, vy = velocity
        speed = (vx**2 + vy**2) ** 0.5

        # Rule 1: People in restricted area → Suspicious
        if class_name in self.SUSPICIOUS_CLASSES:
            if threat_zone in ("HIGH", "CRITICAL"):
                return "Unauthorized", 0.85
            return "Suspicious", 0.72

        # Rule 2: Vehicle stationary for long → Unauthorized
        if class_name in self.VEHICLE_CLASSES:
            if speed < 1.0 and age > 30 and threat_zone != "NONE":
                return "Unauthorized", 0.75
            if speed > 15:  # Moving fast toward boundary
                return "Suspicious", 0.65
            return "Authorized", 0.60

        return "Monitoring", 0.50


class NeuralClassifier(nn.Module):
    """
    ResNet-50 fine-tuned for 3-class authorization classification.
    Train with: python classification/train_classifier.py
    """

    def __init__(self, num_classes: int = 3, pretrained: bool = True):
        super().__init__()
        self.backbone = models.resnet50(
            weights=models.ResNet50_Weights.IMAGENET1K_V2 if pretrained else None
        )
        # Replace final FC for 3-class output
        in_features = self.backbone.fc.in_features
        self.backbone.fc = nn.Sequential(
            nn.Dropout(0.3),
            nn.Linear(in_features, 256),
            nn.ReLU(),
            nn.Linear(256, num_classes)
        )

    def forward(self, x):
        return self.backbone(x)


class ObjectClassifier:
    """
    Main classifier — uses neural model if available, falls back to rules.
    """

    TRANSFORM = T.Compose([
        T.ToPILImage(),
        T.Resize((128, 128)),
        T.ToTensor(),
        T.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])

    CLASS_NAMES = {0: "Authorized", 1: "Unauthorized", 2: "Suspicious"}

    def __init__(self, config_path: str = "configs/config.yaml"):
        with open(config_path, encoding='utf-8') as f:
            cfg = yaml.safe_load(f)

        self.cfg = cfg["classification"]
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.rule_clf = RuleBasedClassifier()

        # Try to load neural model
        model_name = self.cfg.get("model_path", "models/classifier.pth")
        self.neural_model = None
        
        # Resolve path robustly relative to project directories
        from pathlib import Path
        config_dir = Path(config_path).parent
        project_dir = config_dir.parent
        model_path = model_name
        if not os.path.isabs(model_path):
            candidates = [
                project_dir / model_name,
                project_dir.parent / model_name,
                project_dir / "models" / os.path.basename(model_name),
                project_dir.parent / "models" / os.path.basename(model_name),
            ]
            for cand in candidates:
                if cand.exists():
                    model_path = str(cand)
                    break

        if os.path.exists(model_path):
            print(f"[Classifier] Loading neural model from {model_path}...")
            self.neural_model = NeuralClassifier(num_classes=3, pretrained=False)
            self.neural_model.load_state_dict(torch.load(model_path, map_location=self.device))
            self.neural_model.eval().to(self.device)
            print("[Classifier] Neural model loaded.")
        else:
            print("[Classifier] No trained model found — using rule-based classifier.")
            print("             Run 'python classification/train_classifier.py' to train.")

    def classify_crop(self, frame: np.ndarray, bbox: List[float],
                      class_name: str, velocity: tuple,
                      threat_zone: str, age: int, area: float) -> tuple:
        """
        Classify a single tracked object.
        Returns (status: str, confidence: float).
        """
        x1, y1, x2, y2 = [int(v) for v in bbox]

        # Clamp to frame
        h, w = frame.shape[:2]
        x1, y1 = max(0, x1), max(0, y1)
        x2, y2 = min(w, x2), min(h, y2)

        if self.neural_model is not None and (x2 - x1) > 20 and (y2 - y1) > 20:
            crop = frame[y1:y2, x1:x2]
            crop_rgb = cv2.cvtColor(crop, cv2.COLOR_BGR2RGB)
            tensor = self.TRANSFORM(crop_rgb).unsqueeze(0).to(self.device)

            with torch.no_grad():
                logits = self.neural_model(tensor)
                probs = torch.softmax(logits, dim=1)[0]
                cls_idx = probs.argmax().item()
                conf = probs[cls_idx].item()

            return self.CLASS_NAMES[cls_idx], conf

        # Fallback: rule-based
        return self.rule_clf.classify(class_name, velocity, threat_zone, age, area)

    def classify_tracks(self, frame: np.ndarray, tracks: list) -> list:
        """Classify all active tracks in place. Returns updated tracks."""
        for track in tracks:
            status, conf = self.classify_crop(
                frame, track.bbox, track.class_name,
                track.velocity, track.threat_level, track.age, track.area if hasattr(track, 'area') else 0
            )
            track.status = status
            track.confidence = conf

        return tracks
