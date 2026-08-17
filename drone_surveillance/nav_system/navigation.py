"""
engine/navigation.py
Simulation of autonomous drone navigation as per research paper.
Includes GPS patrol logic, PID controllers, and safety returns.
"""

import time
import numpy as np
import yaml

class PIDController:
    """PID controller for drone position stability."""
    def __init__(self, kp, ki, kd):
        self.kp = kp
        self.ki = ki
        self.kd = kd
        self.prev_error = 0
        self.integral = 0

    def compute(self, setpoint, current, dt):
        error = setpoint - current
        self.integral += error * dt
        derivative = (error - self.prev_error) / dt
        self.prev_error = error
        return self.kp * error + self.ki * self.integral + self.kd * derivative

class DroneNavigator:
    """
    Simulates the autonomous navigation module of the drone.
    Handles patrol routes and responds to detections.
    """
    def __init__(self, config_path: str = "configs/config.yaml"):
        with open(config_path, encoding='utf-8') as f:
            cfg = yaml.safe_load(f)
            ncfg = cfg.get("navigation", {})

        self.pid_x = PIDController(**ncfg["pid"])
        self.pid_y = PIDController(**ncfg["pid"])
        self.pid_z = PIDController(**ncfg["pid"])

        # Simulated state
        self.pos = np.array([0.0, 0.0, 30.0]) # [Lat, Lon, Alt] - simulated relative
        self.target = np.array([0.0, 0.0, 30.0])
        self.battery = 1.0
        self.last_update = time.time()
        
        # Patrol route (relative offsets)
        self.patrol_points = [
            [0.0, 0.0, 30.0],
            [100.0, 0.0, 35.0],
            [100.0, 100.0, 30.0],
            [0.0, 100.0, 35.0]
        ]
        self.current_waypoint = 0
        
        self.safety_cfg = ncfg.get("safety", {})

    def update(self) -> dict:
        """Update simulation state."""
        now = time.time()
        dt = now - self.last_update
        self.last_update = now
        
        # 1. Update Position via PID (Simulated physics)
        ux = self.pid_x.compute(self.target[0], self.pos[0], dt)
        uy = self.pid_y.compute(self.target[1], self.pos[1], dt)
        uz = self.pid_z.compute(self.target[2], self.pos[2], dt)
        
        # Apply control (simplified movement)
        self.pos += np.array([ux, uy, uz]) * dt * 5.0 
        
        # 2. Update Battery
        self.battery -= 0.0001 * dt # ~2.5 hours flight time
        
        # 3. Check Safety Returns
        status = "Patrolling"
        if self.battery < self.safety_cfg.get("min_battery", 0.25):
            status = "Returning: Low Battery"
            self.target = np.array([0.0, 0.0, 0.0]) # Home
        
        # 4. Waypoint management
        dist_to_target = np.linalg.norm(self.pos - self.target)
        if dist_to_target < 1.0 and status == "Patrolling":
            self.current_waypoint = (self.current_waypoint + 1) % len(self.patrol_points)
            self.target = np.array(self.patrol_points[self.current_waypoint])

        return {
            "position": self.pos.tolist(),
            "target": self.target.tolist(),
            "battery": self.battery,
            "status": status,
            "waypoint": self.current_waypoint
        }

    def intercept(self, rel_x: float, rel_y: float):
        """Override target to intercept a detection."""
        # Map frame-relative detection to world-relative target
        self.target[0] = self.pos[0] + (rel_x - 0.5) * 50
        self.target[1] = self.pos[1] + (rel_y - 0.5) * 50
        print(f"[Navigator] Intercepting target at {self.target[:2]}")
