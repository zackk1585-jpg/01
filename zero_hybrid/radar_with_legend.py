"""
RADAR WITH LEGEND - v7.0
Displays synchronized fish targets with class colors, sync status, and legend
"""

import cv2
import numpy as np
from typing import List, Dict, Tuple

class RadarWithLegend:
    """Creates radar display with integrated legend"""
    
    def __init__(self, radar_size: int = 400, legend_width: int = 190):
        self.radar_size = radar_size
        self.legend_width = legend_width
        self.total_width = radar_size + legend_width
        self.total_height = 420
        
        self.class_colors = [
            (0, 255, 0),
            (50, 255, 0),
            (100, 255, 0),
            (150, 255, 0),
            (0, 255, 255),
            (0, 200, 255),
            (0, 128, 255),
            (0, 100, 200),
            (0, 0, 255),
            (255, 0, 0),
        ]
        
        self.class_names = [
            "Tiny",
            "Very Small",
            "Small",
            "Small-Medium",
            "Medium",
            "Medium-Large",
            "Large",
            "Very Large",
            "Huge",
            "Colossal"
        ]
    
    def create_display(self, fishes: List, screen_width: int, screen_height: int) -> np.ndarray:
        """Create radar display with legend"""
        canvas = np.zeros((self.total_height, self.total_width, 3), dtype=np.uint8)
        canvas[:] = (20, 20, 20)
        
        radar_region = canvas[:self.radar_size, :self.radar_size]
        self._draw_radar_grid(radar_region, screen_width, screen_height)
        
        self._draw_fishes_on_radar(radar_region, fishes, screen_width, screen_height)
        
        legend_region = canvas[:self.total_height, self.radar_size:]
        self._draw_legend(legend_region, fishes)
        
        return canvas
    
    def _draw_radar_grid(self, radar_region: np.ndarray, width: int, height: int):
        """Draw radar grid with center cross and range rings"""
        h, w = radar_region.shape[:2]
        center_x, center_y = w // 2, h // 2
        
        for radius in [50, 100, 150]:
            cv2.circle(radar_region, (center_x, center_y), radius, (40, 40, 40), 1)
        
        cv2.line(radar_region, (center_x - 20, center_y), (center_x + 20, center_y), (60, 60, 60), 1)
        cv2.line(radar_region, (center_x, center_y - 20), (center_x, center_y + 20), (60, 60, 60), 1)
        
        cv2.putText(radar_region, "N", (center_x - 5, 10), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (100, 100, 100), 1)
        cv2.putText(radar_region, "S", (center_x - 5, h - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (100, 100, 100), 1)
        cv2.putText(radar_region, "W", (5, center_y + 5), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (100, 100, 100), 1)
        cv2.putText(radar_region, "E", (w - 15, center_y + 5), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (100, 100, 100), 1)
    
    def _draw_fishes_on_radar(self, radar_region: np.ndarray, fishes: List, width: int, height: int):
        """Draw fish targets on radar"""
        h, w = radar_region.shape[:2]
        center_x, center_y = w // 2, h // 2
        scale_x = w / max(width, 1) / 2
        scale_y = h / max(height, 1) / 2
        
        for fish in fishes:
            radar_x = int(center_x + (fish.x - width // 2) * scale_x)
            radar_y = int(center_y + (fish.y - height // 2) * scale_y)
            
            radar_x = max(5, min(w - 5, radar_x))
            radar_y = max(5, min(h - 5, radar_y))
            
            color = self.class_colors[min(fish.class_id, 9)]
            
            radius = max(3, min(8, int(np.sqrt(fish.area) / 10)))
            cv2.circle(radar_region, (radar_x, radar_y), radius, color, -1)
            
            if fish.sync_verified:
                cv2.circle(radar_region, (radar_x, radar_y), radius + 3, (0, 255, 0), 1)
            else:
                cv2.circle(radar_region, (radar_x, radar_y), radius + 3, (0, 0, 255), 1)
            
            if fish.speed > 2:
                end_x = int(radar_x + fish.vx * scale_x * 2)
                end_y = int(radar_y + fish.vy * scale_y * 2)
                cv2.arrowedLine(radar_region, (radar_x, radar_y), (end_x, end_y), color, 1, tipLength=0.3)
    
    def _draw_legend(self, legend_region: np.ndarray, fishes: List):
        """Draw class legend with counts and sync status"""
        h, w = legend_region.shape[:2]
        y_offset = 15
        
        cv2.putText(legend_region, "LEGEND", (10, y_offset), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 2)
        y_offset += 25
        
        class_counts = [0] * 10
        sync_counts = [0] * 10
        for fish in fishes:
            if hasattr(fish, 'class_id'):
                class_counts[min(fish.class_id, 9)] += 1
                if hasattr(fish, 'sync_verified') and fish.sync_verified:
                    sync_counts[min(fish.class_id, 9)] += 1
        
        for class_id in range(10):
            if class_counts[class_id] == 0:
                continue
            
            color = self.class_colors[class_id]
            
            cv2.rectangle(legend_region, (10, y_offset - 8), (20, y_offset + 2), color, -1)
            
            text = f"{self.class_names[class_id]} ({class_counts[class_id]})"
            cv2.putText(legend_region, text, (25, y_offset), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (180, 180, 180), 1)
            
            if sync_counts[class_id] > 0:
                sync_text = f"✓{sync_counts[class_id]}"
                cv2.putText(legend_region, sync_text, (w - 50, y_offset), cv2.FONT_HERSHEY_SIMPLEX, 0.3, (0, 255, 0), 1)
            
            y_offset += 18
        
        total_fish = len(fishes)
        total_sync = sum(1 for f in fishes if hasattr(f, 'sync_verified') and f.sync_verified)
        
        y_offset = h - 50
        cv2.putText(legend_region, f"Total: {total_fish}", (10, y_offset), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (200, 200, 200), 1)
        y_offset += 18
        cv2.putText(legend_region, f"Synced: {total_sync}/{total_fish}", (10, y_offset), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 0), 1)