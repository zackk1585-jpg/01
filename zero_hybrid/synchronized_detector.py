"""
SYNCHRONIZED BLOB DETECTION & CLASSIFICATION
Captures mask and screen simultaneously, overlays them to confirm blob motion sync.
Only blobs present in BOTH windows AND in motion (sync) become eligible targets.
"""

import cv2
import numpy as np
import mss
import time
from collections import deque
import threading


class DualWindowCapture:
    """Thread-safe simultaneous capture of mask and screen at 0.25s intervals"""
    
    def __init__(self, region, capture_interval=0.25):
        self.region = region
        self.capture_interval = capture_interval
        self.sct = mss.mss()
        
        self.mask_frame = None
        self.screen_frame = None
        self.capture_lock = threading.Lock()
        self.capture_time = time.time()
        self.frame_count = 0
        
    def capture_synchronized(self, detector_func):
        """Capture mask and screen in tight synchronization"""
        with self.capture_lock:
            # Capture raw screen
            raw_screen = np.array(self.sct.grab(self.region))
            screen_bgr = cv2.cvtColor(raw_screen, cv2.COLOR_BGRA2BGR)
            
            # Generate mask from raw screen
            mask = detector_func(screen_bgr)
            
            self.mask_frame = mask
            self.screen_frame = screen_bgr
            self.frame_count += 1
            self.capture_time = time.time()
            
            return screen_bgr, mask
    
    def get_frames(self):
        """Thread-safe frame retrieval"""
        with self.capture_lock:
            return self.mask_frame.copy() if self.mask_frame is not None else None, \
                   self.screen_frame.copy() if self.screen_frame is not None else None


class OverlayAlignment:
    """Aligns and overlays mask on screen capture for blob verification"""
    
    def __init__(self):
        self.alignment_history = deque(maxlen=10)
        
    def overlay_mask_on_screen(self, screen, mask, alpha=0.5):
        """
        Overlay mask on screen capture
        Returns combined visualization
        """
        if mask is None or screen is None:
            return screen
        
        # Ensure same dimensions
        if screen.shape[:2] != mask.shape:
            mask = cv2.resize(mask, (screen.shape[1], screen.shape[0]))
        
        # Create colored mask overlay
        mask_color = np.zeros_like(screen)
        mask_color[mask > 128] = [0, 255, 0]  # Green for motion regions
        
        # Blend
        overlay = cv2.addWeighted(screen, 1.0 - alpha, mask_color, alpha, 0)
        
        return overlay
    
    def find_blob_intersections(self, screen, mask):
        """
        Find blobs that exist in BOTH screen and mask
        These are the "sync" blobs eligible for targeting
        """
        if mask is None or screen is None:
            return []
        
        # Ensure dimensions match
        if screen.shape[:2] != mask.shape:
            mask = cv2.resize(mask, (screen.shape[1], screen.shape[0]))
        
        # Find contours in mask
        contours_mask, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        # Find contours in grayscale screen
        gray = cv2.cvtColor(screen, cv2.COLOR_BGR2GRAY)
        _, screen_binary = cv2.threshold(gray, 50, 255, cv2.THRESH_BINARY)
        contours_screen, _ = cv2.findContours(screen_binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        # Get bounding boxes
        mask_boxes = [cv2.boundingRect(c) for c in contours_mask]
        screen_boxes = [cv2.boundingRect(c) for c in contours_screen]
        
        # Find intersections (blobs in both)
        intersections = []
        for m_box in mask_boxes:
            mx, my, mw, mh = m_box
            m_center = (mx + mw // 2, my + mh // 2)
            
            for s_box in screen_boxes:
                sx, sy, sw, sh = s_box
                s_center = (sx + sw // 2, sy + sh // 2)
                
                # Check if centers are close (same blob)
                dist = np.sqrt((m_center[0] - s_center[0])**2 + (m_center[1] - s_center[1])**2)
                
                if dist < max(mw, mh, sw, sh):  # Within blob size tolerance
                    # Use average of both centers
                    avg_center = (
                        (m_center[0] + s_center[0]) // 2,
                        (m_center[1] + s_center[1]) // 2
                    )
                    # Use larger box for coverage
                    merged_box = (
                        min(mx, sx),
                        min(my, sy),
                        max(mw, sw),
                        max(mh, sh)
                    )
                    
                    intersections.append({
                        'center': avg_center,
                        'box': merged_box,
                        'mask_box': m_box,
                        'screen_box': s_box,
                        'sync_confidence': 1.0 - (dist / max(mw, mh, sw, sh))
                    })
                    break
        
        return intersections
    
    def draw_intersections(self, overlay, intersections):
        """Draw verified sync blobs on overlay"""
        for blob in intersections:
            cx, cy = blob['center']
            x, y, w, h = blob['box']
            conf = blob['sync_confidence']
            
            # Color by sync confidence
            color = (0, int(255 * conf), int(100 * (1 - conf)))  # Green->Red gradient
            
            # Draw bounding box
            cv2.rectangle(overlay, (x, y), (x + w, y + h), color, 2)
            
            # Draw center dot
            cv2.circle(overlay, (cx, cy), 5, color, -1)
            
            # Draw confidence label
            cv2.putText(overlay, f"Sync:{conf:.0%}", (x, y - 5),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1)
        
        return overlay


class SyncMotionClassifier:
    """
    Classifies fish based on combined mask + screen analysis
    Only processes blobs that pass sync validation
    """
    
    def __init__(self):
        self.fish_database = {}  # Track fish across frames
        self.next_id = 0
        self.sync_history = deque(maxlen=30)  # 1 sec @ 30fps
        
    def classify_from_intersection(self, intersection, screen):
        """
        Classify fish using combined overlay data
        Analyze size, shape, motion from merged view
        """
        x, y, w, h = intersection['box']
        cx, cy = intersection['center']
        sync_conf = intersection['sync_confidence']
        
        # Extract blob region
        if x + w > screen.shape[1]:
            w = screen.shape[1] - x
        if y + h > screen.shape[0]:
            h = screen.shape[0] - y
        
        if w <= 0 or h <= 0:
            return None
        
        blob_region = screen[y:y+h, x:x+w]
        
        # Calculate features
        area = w * h
        aspect_ratio = w / max(h, 1)
        
        # Get color histogram
        hist = self._get_color_histogram(blob_region)
        
        # Classify by size and aspect ratio
        if area < 100:
            fish_class = 0  # Tiny
        elif area < 300:
            fish_class = 1  # Small
        elif area < 600:
            fish_class = 2  # Medium
        elif area < 1200:
            fish_class = 3  # Large
        elif area < 2500:
            fish_class = 4  # XL
        else:
            fish_class = 5  # Huge
        
        # Adjust class based on aspect ratio
        if aspect_ratio > 3 or aspect_ratio < 0.3:
            fish_class = max(0, fish_class - 1)  # Elongated = smaller class
        
        return {
            'id': self.next_id,
            'class': fish_class,
            'area': area,
            'aspect_ratio': aspect_ratio,
            'center': (cx, cy),
            'box': (x, y, w, h),
            'sync_confidence': sync_conf,
            'histogram': hist,
            'timestamp': time.time()
        }
    
    def _get_color_histogram(self, region):
        """Extract color features for fish identification"""
        if region.size == 0:
            return [0] * 9
        
        hist = []
        for channel in range(3):  # BGR
            h = cv2.calcHist([region], [channel], None, [3], [0, 256])
            hist.extend(h.flatten()[:3])
        
        return hist
    
    def track_fish(self, intersections, screen):
        """Track fish across frames, classify only sync blobs"""
        current_fish = []
        
        for intersection in intersections:
            fish = self.classify_from_intersection(intersection, screen)
            if fish:
                current_fish.append(fish)
                self.next_id += 1
        
        self.sync_history.append(len(current_fish))
        return current_fish


def create_synchronized_pipeline(region):
    """Create full synchronized detection pipeline"""
    
    capture = DualWindowCapture(region, capture_interval=0.25)
    alignment = OverlayAlignment()
    classifier = SyncMotionClassifier()
    
    return {
        'capture': capture,
        'alignment': alignment,
        'classifier': classifier
    }
