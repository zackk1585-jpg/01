"""
ADVANCED PREDICTOR AI - v7.0
Convergence detection, splash damage prediction, autofire management
"""

import numpy as np
from collections import deque
from typing import List, Dict

class CorruptionHandler:
    """Handles data corruption detection"""
    
    def __init__(self):
        self.error_count = 0
        self.total_frames = 0
    
    def get_data_quality(self):
        """Get data quality metric"""
        if self.total_frames == 0:
            return 1.0
        return 1.0 - (self.error_count / self.total_frames)


class AutofireManager:
    """Manages autofire logic and timing"""
    
    def __init__(self):
        self.auto_fire_enabled = False
        self.fire_rate = 0.1
        self.last_fire_time = 0
    
    def should_fire(self, fish):
        """Determine if should fire on fish"""
        import time
        current_time = time.time()
        if current_time - self.last_fire_time > self.fire_rate:
            self.last_fire_time = current_time
            return True
        return False


class AdvancedPredictorAI:
    """Advanced prediction system"""
    
    def __init__(self):
        self.corruption_handler = CorruptionHandler()
        self.autofire_manager = AutofireManager()
        self.convergence_points = deque(maxlen=50)
        self.splash_zones = deque(maxlen=100)
    
    def process_frame(self, fishes, frame_id):
        """Process frame with AI"""
        self.corruption_handler.total_frames += 1
        
        result = {
            'convergence_detected': False,
            'splash_zones': [],
            'recommendations': []
        }
        
        if not fishes:
            return result
        
        if len(fishes) > 2:
            for i, f1 in enumerate(fishes):
                for f2 in fishes[i+1:]:
                    dist = np.sqrt((f1.x - f2.x)**2 + (f1.y - f2.y)**2)
                    if dist < 100:
                        result['convergence_detected'] = True
                        mid_x = (f1.x + f2.x) // 2
                        mid_y = (f1.y + f2.y) // 2
                        result['splash_zones'].append({'x': mid_x, 'y': mid_y, 'radius': 50})
        
        return result