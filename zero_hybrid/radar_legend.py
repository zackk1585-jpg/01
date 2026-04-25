"""
RADAR LEGEND & VISUAL GUIDANCE SYSTEM
Displays dot meanings and fish classifications on radar overlay
"""

import cv2
import numpy as np


class RadarLegend:
    """Creates and manages radar legend display"""
    
    def __init__(self):
        self.dot_meanings = {
            'sync_confirmed': {
                'color': (0, 255, 0),  # Green
                'meaning': 'Motion-sync blob (eligible)',
                'radius': 6
            },
            'high_confidence': {
                'color': (0, 165, 255),  # Orange
                'meaning': 'High confidence target',
                'radius': 7
            },
            'aggressive': {
                'color': (0, 0, 255),  # Red
                'meaning': 'Priority aggressive target',
                'radius': 8
            },
            'marginal': {
                'color': (200, 200, 0),  # Cyan
                'meaning': 'Marginal target',
                'radius': 4
            },
            'stationary': {
                'color': (100, 100, 100),  # Gray
                'meaning': 'Static (no motion)',
                'radius': 3
            },
            'clustered': {
                'color': (255, 0, 255),  # Magenta
                'meaning': 'Clustered targets',
                'radius': 5
            }
        }
        
        self.fish_classes = {
            0: {'name': 'Minnow', 'color': (200, 200, 255), 'value': 1},      # Light blue
            1: {'name': 'Small', 'color': (0, 255, 0), 'value': 2},           # Green
            2: {'name': 'Medium', 'color': (0, 255, 255), 'value': 5},        # Yellow
            3: {'name': 'Large', 'color': (0, 165, 255), 'value': 10},        # Orange
            4: {'name': 'XL', 'color': (0, 0, 255), 'value': 20},             # Red
            5: {'name': 'HUGE', 'color': (255, 0, 0), 'value': 50}            # Blue
        }
    
    def draw_legend_panel(self, width=250, height=600):
        """Create legend panel showing all dot meanings"""
        legend = np.zeros((height, width, 3), dtype=np.uint8)
        
        y_offset = 20
        
        # Title
        cv2.putText(legend, "RADAR LEGEND", (10, y_offset),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        y_offset += 35
        
        # Separator
        cv2.line(legend, (10, y_offset), (width - 10, y_offset), (100, 100, 100), 1)
        y_offset += 20
        
        # Dot meanings section
        cv2.putText(legend, "MOTION SYNC STATUS:", (10, y_offset),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)
        y_offset += 20
        
        for status, info in self.dot_meanings.items():
            cv2.circle(legend, (20, y_offset), info['radius'], info['color'], -1)
            cv2.putText(legend, info['meaning'], (45, y_offset + 4),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.35, (255, 255, 255), 1)
            y_offset += 22
        
        # Fish class section
        y_offset += 10
        cv2.putText(legend, "FISH CLASSES:", (10, y_offset),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)
        y_offset += 20
        
        for class_id, class_info in self.fish_classes.items():
            cv2.circle(legend, (20, y_offset), 5, class_info['color'], -1)
            label = f"{class_info['name']} ({class_info['value']}pts)"
            cv2.putText(legend, label, (45, y_offset + 4),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.35, (255, 255, 255), 1)
            y_offset += 20
        
        # Control info
        y_offset += 10
        cv2.putText(legend, "CONTROLS:", (10, y_offset),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)
        y_offset += 20
        controls = [
            "Q: Quit",
            "+: Aggressive",
            "-: Conservative",
            "Space: Freeze"
        ]
        for control in controls:
            cv2.putText(legend, control, (10, y_offset),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.35, (100, 200, 255), 1)
            y_offset += 18
        
        return legend
    
    def draw_fish_class_indicator(self, radar, fish_list, scale_x, scale_y):
        """Draw fish dots on radar with class-based coloring"""
        for fish in fish_list:
            if fish['class'] not in self.fish_classes:
                continue
            
            x = int(fish['center'][0] * scale_x)
            y = int(fish['center'][1] * scale_y)
            
            # Clamp to radar bounds
            if x < 0 or y < 0 or x >= radar.shape[1] or y >= radar.shape[0]:
                continue
            
            class_info = self.fish_classes[fish['class']]
            color = class_info['color']
            
            # Draw dot size based on confidence
            radius = int(3 + fish['sync_confidence'] * 4)
            cv2.circle(radar, (x, y), radius, color, -1)
            
            # Draw outline
            cv2.circle(radar, (x, y), radius, (255, 255, 255), 1)
    
    def draw_target_indicator(self, radar, target_fish, scale_x, scale_y):
        """Draw special indicator for current target"""
        if target_fish is None:
            return
        
        x = int(target_fish['center'][0] * scale_x)
        y = int(target_fish['center'][1] * scale_y)
        
        # Clamp to radar bounds
        if x < 0 or y < 0 or x >= radar.shape[1] or y >= radar.shape[0]:
            return
        
        # Draw targeting reticle
        cv2.circle(radar, (x, y), 12, (0, 255, 255), 2)  # Cyan circle
        cv2.line(radar, (x - 15, y), (x + 15, y), (0, 255, 255), 1)  # Crosshair
        cv2.line(radar, (x, y - 15), (x, y + 15), (0, 255, 255), 1)
    
    def draw_aggression_indicator(self, radar, aggression_level, width=None):
        """Draw aggression meter that stays visible"""
        if width is None:
            width = radar.shape[1]
        
        # Draw aggression bar at bottom
        bar_height = 20
        bar_y = radar.shape[0] - bar_height
        
        # Background
        cv2.rectangle(radar, (5, bar_y), (width - 5, radar.shape[0] - 2),
                     (50, 50, 50), -1)
        
        # Aggression fill
        fill_width = int((width - 10) * aggression_level)
        if aggression_level < 0.4:
            color = (0, 255, 0)  # Green = conservative
        elif aggression_level < 0.7:
            color = (0, 255, 255)  # Yellow = balanced
        else:
            color = (0, 0, 255)  # Red = aggressive
        
        cv2.rectangle(radar, (5, bar_y), (5 + fill_width, radar.shape[0] - 2),
                     color, -1)
        
        # Outline
        cv2.rectangle(radar, (5, bar_y), (width - 5, radar.shape[0] - 2),
                     (200, 200, 200), 1)
        
        # Label
        label = f"AGG:{aggression_level:.0%}"
        cv2.putText(radar, label, (10, radar.shape[0] - 5),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)
    
    def draw_fullscreen_aggression(self, frame, aggression_level, position='top-right'):
        """Draw aggression meter overlay even in fullscreen"""
        h, w = frame.shape[:2]
        
        # Meter dimensions
        meter_w = 150
        meter_h = 30
        
        # Position
        if position == 'top-right':
            x, y = w - meter_w - 10, 10
        elif position == 'top-left':
            x, y = 10, 10
        elif position == 'bottom-right':
            x, y = w - meter_w - 10, h - meter_h - 10
        else:  # bottom-left
            x, y = 10, h - meter_h - 10
        
        # Semi-transparent background
        overlay = frame.copy()
        cv2.rectangle(overlay, (x, y), (x + meter_w, y + meter_h), (0, 0, 0), -1)
        cv2.addWeighted(overlay, 0.6, frame, 0.4, 0, frame)
        
        # Color by aggression
        if aggression_level < 0.4:
            color = (0, 255, 0)  # Green
            mode = "CONSERVATIVE"
        elif aggression_level < 0.7:
            color = (0, 255, 255)  # Yellow
            mode = "BALANCED"
        else:
            color = (0, 0, 255)  # Red
            mode = "AGGRESSIVE"
        
        # Draw meter
        fill_w = int((meter_w - 4) * aggression_level)
        cv2.rectangle(frame, (x + 2, y + 2), (x + 2 + fill_w, y + meter_h - 2),
                     color, -1)
        
        # Border
        cv2.rectangle(frame, (x, y), (x + meter_w, y + meter_h), (255, 255, 255), 2)
        
        # Text
        cv2.putText(frame, f"AGG: {aggression_level:.0%}", (x + 5, y + 20),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1)
        
        return frame
    
    def get_class_info(self, class_id):
        """Get info about a fish class"""
        return self.fish_classes.get(class_id, {
            'name': 'Unknown',
            'color': (128, 128, 128),
            'value': 0
        })
    
    def get_dot_color_by_status(self, status):
        """Get color for a specific target status"""
        if status in self.dot_meanings:
            return self.dot_meanings[status]['color']
        return (128, 128, 128)  # Gray for unknown
