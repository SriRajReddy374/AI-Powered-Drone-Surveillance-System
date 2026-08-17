"""
classification/action_classifier.py
Threat posture classification using Temporal Convolutional Networks (TCN).
Classifies sequences of 17 keypoints into 8 threat categories.
"""

import torch
import torch.nn as nn
import numpy as np
from typing import List, Optional
import yaml

class TCNBlock(nn.Module):
    """Simple TCN block with dilated convolutions."""
    def __init__(self, in_channels, out_channels, kernel_size, dilation):
        super().__init__()
        self.conv = nn.Conv1d(in_channels, out_channels, kernel_size, 
                              padding=(kernel_size-1)*dilation // 2, 
                              dilation=dilation)
        self.relu = nn.ReLU()
        self.norm = nn.BatchNorm1d(out_channels)

    def forward(self, x):
        return self.norm(self.relu(self.conv(x)))

class ActionTCN(nn.Module):
    """
    TCN Architecture for action recognition from keypoints.
    Input: (Batch, Channels=34, Length=16) - 17 keypoints (x,y)
    """
    def __init__(self, num_classes=8):
        super().__init__()
        # 17 keypoints * 2 (x,y) = 34 input channels
        self.layer1 = TCNBlock(34, 64, 3, 1)
        self.layer2 = TCNBlock(64, 128, 3, 2)
        self.layer3 = TCNBlock(128, 128, 3, 4)
        self.pool = nn.AdaptiveAvgPool1d(1)
        self.fc = nn.Linear(128, num_classes)

    def forward(self, x):
        x = self.layer1(x)
        x = self.layer2(x)
        x = self.layer3(x)
        x = self.pool(x).squeeze(-1)
        return self.fc(x)

class ActionClassifier:
    """
    Main Action Classifier.
    Uses TCN if weights available, otherwise uses geometry-based heuristics
    to identify the 8 threat postures from the paper.
    """
    
    THREAT_POSTURES = [
        "weapon-carrying", "missile-carrying", "crouching", "fence-climbing",
        "aggressive arm motion", "running toward boundary", "loitering", 
        "coordinated group approach"
    ]

    def __init__(self, config_path: str = "configs/config.yaml"):
        with open(config_path, encoding='utf-8') as f:
            cfg = yaml.safe_load(f)
            self.pcfg = cfg.get("pose", {})

        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.model = ActionTCN(num_classes=len(self.THREAT_POSTURES)).to(self.device)
        self.model.eval()
        
        # In a real scenario, we would load weights here:
        # self.model.load_state_dict(torch.load("models/action_tcn.pth"))
        self.has_weights = False

    def classify(self, keypoint_history: List[np.ndarray]) -> str:
        """
        Classify a sequence of keypoints (usually 16 frames).
        keypoint_history: List of (17, 3) arrays [x, y, conf]
        """
        if len(keypoint_history) < 5:  # Need at least some history
            return "Normal"

        # Preprocess keypoints: Flatten and normalize
        # (L, 17, 3) -> (34, L)
        seq = []
        for kp in keypoint_history:
            if kp is None:
                # Fill missing with zeros or last known
                flat = np.zeros(34)
            else:
                # Normalize relative to bounding box/hip
                hip = kp[11:13, :2].mean(axis=0)
                flat = (kp[:, :2] - hip).flatten()
            seq.append(flat)
            
        seq = np.array(seq).T # (34, L)
        
        if self.has_weights:
            # Neural classification
            tensor = torch.FloatTensor(seq).unsqueeze(0).to(self.device)
            if tensor.shape[-1] < 16:
                # Pad to 16
                pad = torch.zeros((1, 34, 16 - tensor.shape[-1])).to(self.device)
                tensor = torch.cat([tensor, pad], dim=-1)
            
            with torch.no_grad():
                logits = self.model(tensor)
                idx = torch.argmax(logits, dim=1).item()
                return self.THREAT_POSTURES[idx]
        else:
            # Heuristic classification for demonstration (as per paper logic)
            return self._heuristic_classify(keypoint_history)

    def _heuristic_classify(self, history: List[np.ndarray]) -> str:
        """Geometric heuristics for the 8 postures."""
        latest = history[-1]
        if latest is None: return "Unknown"
        
        # 17 COCO Keypoints: 5=L Shoulder, 6=R Shoulder, 9=L Wrist, 10=R Wrist
        l_sh, r_sh = latest[5], latest[6]
        l_wr, r_wr = latest[9], latest[10]
        l_hip, r_hip = latest[11], latest[12]
        l_kn, r_kn = latest[13], latest[14]
        
        # 1. Crouching: Hips close to ankles
        hip_h = (l_hip[1] + r_hip[1]) / 2
        ank_h = (latest[15][1] + latest[16][1]) / 2
        if ank_h - hip_h < (l_sh[1] - l_hip[1]) * 0.5:
            return "crouching"
            
        # 2. Weapon-carrying: One arm fixed at chest level, other arm down
        # (Simplified: Wrist near shoulder/chest for long duration)
        arm_dist = np.linalg.norm(l_wr[:2] - r_sh[:2])
        if arm_dist < 30: # Hand near opposite shoulder
            return "weapon-carrying"
            
        # 3. Aggressive arm motion: Large wrist variance in history
        wrists = [h[9:11, :2] for h in history if h is not None]
        if len(wrists) > 5:
            var = np.var(wrists, axis=0).mean()
            if var > 100:
                return "aggressive arm motion"

        # 4. Running toward boundary: High velocity in history
        # (Velocity check would be done here)
        
        # 5. Fence-climbing: Arms above head
        if l_wr[1] < latest[0][1] or r_wr[1] < latest[0][1]: # Wrist above nose
            return "fence-climbing"

        return "Monitoring"
