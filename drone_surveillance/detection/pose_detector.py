"""
detection/pose_detector.py
YOLOv8-Pose based keypoint extractor for human threat posture analysis.
Extracts 17 COCO keypoints from detected persons.
"""

import cv2
import numpy as np
import torch
from ultralytics import YOLO
from typing import List, Optional, Dict
import yaml

class DronePoseDetector:
    """
    YOLOv8-Pose detector for aerial surveillance.
    Used to extract skeletal keypoints for action recognition.
    """

    def __init__(self, config_path: str = "configs/config.yaml"):
        with open(config_path, encoding='utf-8') as f:
            cfg = yaml.safe_load(f)
            self.pcfg = cfg.get("pose", {})
            self.dcfg = cfg.get("detection", {})

        model_name = self.pcfg.get("model", "yolov8n-pose.pt")
        
        # Resolve path robustly relative to project directories
        import os
        from pathlib import Path
        config_dir = Path(config_path).parent
        project_dir = config_dir.parent
        model_path = model_name
        if not os.path.isabs(model_path):
            candidates = [
                project_dir / model_name,
                project_dir.parent / model_name,
                project_dir / "models" / model_name,
                project_dir.parent / "models" / model_name,
            ]
            for cand in candidates:
                if cand.exists():
                    model_path = str(cand)
                    break

        print(f"[Pose] Loading {model_path}...")
        self.model = YOLO(model_path)
        
        self.conf = self.pcfg.get("confidence", 0.5)
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        
        # COCO Keypoint mapping (for reference)
        self.KEYPOINTS = [
            "nose", "left_eye", "right_eye", "left_ear", "right_ear",
            "left_shoulder", "right_shoulder", "left_elbow", "right_elbow",
            "left_wrist", "right_wrist", "left_hip", "right_hip",
            "left_knee", "right_knee", "left_ankle", "right_ankle"
        ]

    def extract_keypoints(self, frame: np.ndarray, bboxes: List[List[float]]) -> List[Optional[np.ndarray]]:
        """
        Extract keypoints for specific bounding boxes (persons).
        Returns a list of keypoint arrays (17, 3) where each row is [x, y, conf].
        """
        if not bboxes:
            return []

        # Optimization: Run pose model on the full frame ONCE with reduced imgsz to dramatically improve FPS
        pose_results = self.model(frame, conf=self.conf, device=self.device, verbose=False, imgsz=640)
        
        if not pose_results or pose_results[0].keypoints is None or len(pose_results[0].keypoints) == 0:
            return [None] * len(bboxes)

        pose_boxes = pose_results[0].boxes.xyxy.cpu().numpy()
        pose_kpts = pose_results[0].keypoints.data.cpu().numpy()

        results = []
        for bbox in bboxes:
            x1, y1, x2, y2 = [int(v) for v in bbox]
            cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
            
            best_idx = -1
            min_dist = float('inf')
            
            # Match the detections based on center proximity
            for i, pbox in enumerate(pose_boxes):
                px1, py1, px2, py2 = pbox
                pcx, pcy = (px1 + px2) / 2, (py1 + py2) / 2
                dist = (cx - pcx)**2 + (cy - pcy)**2
                
                # Check if the centers are reasonably close to belong to the same person
                if dist < min_dist and dist < ((x2 - x1)**2 + (y2 - y1)**2):
                    min_dist = dist
                    best_idx = i
                    
            if best_idx != -1:
                results.append(pose_kpts[best_idx])
            else:
                results.append(None)

        return results

    def draw_skeleton(self, frame: np.ndarray, keypoints: np.ndarray) -> np.ndarray:
        """Draw the 17 keypoints and skeleton on the frame."""
        out = frame.copy()
        if keypoints is None:
            return out

        # Skeleton connections (COCO)
        CONNECTIONS = [
            (0, 1), (0, 2), (1, 3), (2, 4), (5, 6), (5, 7), (7, 9), (6, 8), (8, 10),
            (5, 11), (6, 12), (11, 12), (11, 13), (13, 15), (12, 14), (14, 16)
        ]

        for kp in keypoints:
            x, y, conf = kp
            if conf > 0.5:
                cv2.circle(out, (int(x), int(y)), 3, (0, 255, 255), -1)

        for start, end in CONNECTIONS:
            if keypoints[start][2] > 0.5 and keypoints[end][2] > 0.5:
                pt1 = (int(keypoints[start][0]), int(keypoints[start][1]))
                pt2 = (int(keypoints[end][0]), int(keypoints[end][1]))
                cv2.line(out, pt1, pt2, (0, 255, 0), 2)

        return out
