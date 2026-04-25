"""
AGGRESSION OVERLAY - v7.0
Always-on aggression meter with real-time state updates and fullscreen compositing
"""

import cv2
import numpy as np
import threading
from typing import Tuple

class AggressionOverlay:
    """Aggression meter overlay system"""
    
    def __init__(self, width: int = 300, height: int = 180):
        self.width = width
        self.height = height
        self.overlay_img = np.zeros((height, width, 3), dtype=np.uint8)
        
        self.lock = threading.Lock()
        self.aggression_level = 0
        self.forcing_active = False
        self.autofire_enabled = False
        self.threshold = 0.7
        
        self.update_state()
    
    def update_state(self, aggression_level: int = None, forcing_active: bool = None, 
                     autofire_enabled: bool = None, threshold: float = None):
        """Update meter state (thread-safe)"""
        with self.lock:
            if aggression_level is not None:
                self.aggression_level = max(0, min(200, aggression_level))
            if forcing_active is not None:
                self.forcing_active = forcing_active
            if autofire_enabled is not None:
                self.autofire_enabled = autofire_enabled
            if threshold is not None:
                self.threshold = threshold
            
            self._generate_overlay()
    
    def _generate_overlay(self):
        """Generate the overlay image"""
        self.overlay_img = np.zeros((self.height, self.width, 3), dtype=np.uint8)
        self.overlay_img[:] = (15, 15, 15)
        
        cv2.rectangle(self.overlay_img, (0, 0), (self.width, 30), (30, 30, 30), -1)
        cv2.putText(self.overlay_img, "AGGRESSION METER", (10, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        
        bar_height = 20
        bar_width = self.width - 20
        bar_x = 10
        bar_y = 40
        
        cv2.rectangle(self.overlay_img, (bar_x, bar_y), (bar_x + bar_width, bar_y + bar_height), (50, 50, 50), -1)
        
        fill_width = int(bar_width * (self.aggression_level / 200.0))
        if self.aggression_level < 67:
            color = (0, 255, 0)
        elif self.aggression_level < 133:
            color = (0, 255, 255)
        else:
            color = (0, 0, 255)
        
        if fill_width > 0:
            cv2.rectangle(self.overlay_img, (bar_x, bar_y), (bar_x + fill_width, bar_y + bar_height), color, -1)
        
        cv2.rectangle(self.overlay_img, (bar_x, bar_y), (bar_x + bar_width, bar_y + bar_height), (150, 150, 150), 1)
        
        percentage = int((self.aggression_level / 200.0) * 100)
        cv2.putText(self.overlay_img, f"{percentage}%", (self.width - 50, bar_y + 15), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)
        
        y_offset = 70
        
        forcing_text = "FORCING: ON" if self.forcing_active else "FORCING: OFF"
        forcing_color = (0, 100, 255) if self.forcing_active else (100, 100, 100)
        cv2.putText(self.overlay_img, forcing_text, (10, y_offset), cv2.FONT_HERSHEY_SIMPLEX, 0.35, forcing_color, 1)
        
        y_offset += 18
        autofire_text = "AUTOFIRE: ON" if self.autofire_enabled else "AUTOFIRE: OFF"
        autofire_color = (0, 255, 0) if self.autofire_enabled else (100, 100, 100)
        cv2.putText(self.overlay_img, autofire_text, (10, y_offset), cv2.FONT_HERSHEY_SIMPLEX, 0.35, autofire_color, 1)
        
        y_offset += 18
        cv2.putText(self.overlay_img, f"Threshold: {self.threshold:.1f}", (10, y_offset), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.35, (100, 100, 100), 1)
        
        y_offset += 25
        if self.aggression_level < 67:
            level_text = "CONSERVATIVE"
            level_color = (0, 255, 0)
        elif self.aggression_level < 133:
            level_text = "BALANCED"
            level_color = (0, 255, 255)
        else:
            level_text = "AGGRESSIVE"
            level_color = (0, 0, 255)
        
        cv2.putText(self.overlay_img, level_text, (10, y_offset), cv2.FONT_HERSHEY_SIMPLEX, 0.4, level_color, 2)
        
        cv2.rectangle(self.overlay_img, (0, 0), (self.width - 1, self.height - 1), (80, 80, 80), 2)
    
    def composite_on_frame(self, frame: np.ndarray, position: str = 'top-right', opacity: float = 0.85) -> np.ndarray:
        """Composite overlay onto frame at specified position"""
        try:
            with self.lock:
                overlay_copy = self.overlay_img.copy()
            
            if overlay_copy is None or overlay_copy.size == 0:
                return frame
            
            h, w = frame.shape[:2]
            oh, ow = overlay_copy.shape[:2]
            
            if position == 'top-right':
                x = w - ow - 10
                y = 10
            elif position == 'top-left':
                x = 10
                y = 10
            elif position == 'bottom-right':
                x = w - ow - 10
                y = h - oh - 10
            elif position == 'bottom-left':
                x = 10
                y = h - oh - 10
            else:
                x = (w - ow) // 2
                y = (h - oh) // 2
            
            x = max(0, min(x, w - ow))
            y = max(0, min(y, h - oh))
            
            roi = frame[y:y+oh, x:x+ow]
            blended = cv2.addWeighted(overlay_copy, opacity, roi, 1 - opacity, 0)
            frame[y:y+oh, x:x+ow] = blended
            
            return frame
        except Exception as e:
            return frame
    
    def get_overlay_image(self) -> np.ndarray:
        """Get current overlay image"""
        with self.lock:
            return self.overlay_img.copy()
    
    def display_standalone_window(self):
        """Display overlay in separate window for debugging"""
        with self.lock:
            overlay = self.overlay_img.copy()
        try:
            cv2.imshow("AGGRESSION_OVERLAY", overlay)
        except Exception as e:
            pass