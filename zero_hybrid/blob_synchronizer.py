"""
BLOB SYNCHRONIZER - v7.0
Dual screenshot alignment, blob matching, and shape-based fish classification
"""

import cv2
import numpy as np
import mss
import time
from collections import deque, defaultdict
from typing import List, Tuple, Dict, Optional

class DualScreenshotCapture:
    """Capture both mask and screen windows simultaneously"""
    
    def __init__(self, region: dict, capture_interval: float = 0.25):
        self.region = region
        self.capture_interval = capture_interval
        self.last_capture_time = time.time()
        self.sct = mss.mss()
        self.capture_history = deque(maxlen=10)
        
    def should_capture(self) -> bool:
        """Check if enough time passed for next capture"""
        return time.time() - self.last_capture_time >= self.capture_interval
    
    def capture_dual_frames(self, frame, motion_mask) -> Dict:
        """Capture frame and motion mask simultaneously"""
        if not self.should_capture():
            return None
        
        self.last_capture_time = time.time()
        
        screen_frame = frame.copy()
        mask_frame = cv2.cvtColor(motion_mask, cv2.COLOR_GRAY2BGR)
        
        capture_data = {
            'screen_frame': screen_frame,
            'mask_frame': mask_frame,
            'timestamp': time.time(),
            'region': self.region
        }
        
        self.capture_history.append(capture_data)
        return capture_data


class BlobAlignmentEngine:
    """Feature-based alignment of mask and screen blobs"""
    
    def __init__(self):
        self.detector = cv2.ORB_create(nfeatures=500)
        self.matcher = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
        self.alignment_history = deque(maxlen=50)
        
    def extract_blob_centroids(self, binary_mask: np.ndarray) -> List[Tuple[int, int, int, int]]:
        """Extract blob bounding boxes and centroids from binary image"""
        contours, _ = cv2.findContours(binary_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        blobs = []
        for contour in contours:
            area = cv2.contourArea(contour)
            if area < 20:
                continue
            
            x, y, w, h = cv2.boundingRect(contour)
            blobs.append((x, y, w, h))
        
        return blobs
    
    def align_frames(self, screen_frame: np.ndarray, mask_frame: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """Align mask frame to screen frame using feature matching"""
        try:
            gray_screen = cv2.cvtColor(screen_frame, cv2.COLOR_BGR2GRAY)
            gray_mask = cv2.cvtColor(mask_frame, cv2.COLOR_BGR2GRAY)
            
            kp1, des1 = self.detector.detectAndCompute(gray_screen, None)
            kp2, des2 = self.detector.detectAndCompute(gray_mask, None)
            
            if des1 is None or des2 is None or len(kp1) < 4 or len(kp2) < 4:
                return screen_frame, mask_frame
            
            matches = self.matcher.match(des1, des2)
            matches = sorted(matches, key=lambda x: x.distance)[:20]
            
            if len(matches) < 4:
                return screen_frame, mask_frame
            
            src_pts = np.float32([kp1[m.queryIdx].pt for m in matches]).reshape(-1, 1, 2)
            dst_pts = np.float32([kp2[m.trainIdx].pt for m in matches]).reshape(-1, 1, 2)
            
            H, mask_h = cv2.findHomography(src_pts, dst_pts, cv2.RANSAC, 5.0)
            
            if H is not None:
                h, w = screen_frame.shape[:2]
                aligned_mask = cv2.warpPerspective(mask_frame, H, (w, h))
                
                self.alignment_history.append({
                    'timestamp': time.time(),
                    'matches': len(matches),
                    'homography': H.tolist()
                })
                
                return screen_frame, aligned_mask
        except Exception as e:
            pass
        
        return screen_frame, mask_frame


class BlobSyncVerifier:
    """Verify that blobs are truly synchronized (present in both and moving)"""
    
    def __init__(self, sync_threshold: float = 0.7):
        self.sync_threshold = sync_threshold
        self.verified_blobs = deque(maxlen=100)
        
    def match_blobs(self, screen_blobs: List[Tuple], mask_blobs: List[Tuple]) -> List[Dict]:
        """Match screen blobs to mask blobs within proximity threshold"""
        matched = []
        distance_threshold = 40
        
        for sx, sy, sw, sh in screen_blobs:
            scx = sx + sw // 2
            scy = sy + sh // 2
            
            best_match = None
            best_dist = float('inf')
            
            for mx, my, mw, mh in mask_blobs:
                mcx = mx + mw // 2
                mcy = my + mh // 2
                
                dist = np.sqrt((scx - mcx)**2 + (scy - mcy)**2)
                
                if dist < best_dist and dist < distance_threshold:
                    best_match = (mx, my, mw, mh)
                    best_dist = dist
            
            if best_match:
                matched.append({
                    'screen_bbox': (sx, sy, sw, sh),
                    'mask_bbox': best_match,
                    'distance': best_dist,
                    'sync_quality': 1.0 - (best_dist / distance_threshold)
                })
        
        return matched
    
    def verify_motion_sync(self, blob_match: Dict, prev_blobs: List[Dict]) -> bool:
        """Check if blob is truly moving (present in both current and previous frames)"""
        curr_x = blob_match['screen_bbox'][0]
        curr_y = blob_match['screen_bbox'][1]
        
        for prev in prev_blobs:
            prev_x = prev['screen_bbox'][0]
            prev_y = prev['screen_bbox'][1]
            
            motion = np.sqrt((curr_x - prev_x)**2 + (curr_y - prev_y)**2)
            if motion > 1.0:
                blob_match['is_moving'] = True
                blob_match['motion_pixels'] = motion
                return True
        
        blob_match['is_moving'] = False
        blob_match['motion_pixels'] = 0
        return False


class ShapeBasedClassAssigner:
    """Assign fish class based on shape metrics from aligned screenshots"""
    
    def __init__(self):
        self.shape_signatures = defaultdict(list)
        self.class_templates = {
            0: {'area_range': (0, 100), 'aspect_range': (0.3, 3.0)},
            1: {'area_range': (100, 300), 'aspect_range': (0.3, 3.0)},
            2: {'area_range': (300, 600), 'aspect_range': (0.3, 3.0)},
            3: {'area_range': (600, 1200), 'aspect_range': (0.3, 3.0)},
            4: {'area_range': (1200, 2500), 'aspect_range': (0.3, 3.0)},
            5: {'area_range': (2500, 5000), 'aspect_range': (0.3, 3.0)},
            6: {'area_range': (5000, 10000), 'aspect_range': (0.3, 3.0)},
            7: {'area_range': (10000, 20000), 'aspect_range': (0.3, 3.0)},
            8: {'area_range': (20000, 50000), 'aspect_range': (0.3, 3.0)},
            9: {'area_range': (50000, 100000), 'aspect_range': (0.3, 3.0)}
        }
    
    def extract_shape_metrics(self, bbox: Tuple[int, int, int, int]) -> Dict:
        """Extract shape metrics from bounding box"""
        x, y, w, h = bbox
        area = w * h
        aspect = w / max(h, 1)
        perimeter = 2 * (w + h)
        compactness = (4 * np.pi * area) / max(perimeter**2, 1)
        
        return {
            'area': area,
            'width': w,
            'height': h,
            'aspect': aspect,
            'perimeter': perimeter,
            'compactness': compactness
        }
    
    def assign_class(self, screen_bbox: Tuple, mask_bbox: Tuple) -> Tuple[int, float]:
        """Assign class based on combined shape metrics from both images"""
        screen_metrics = self.extract_shape_metrics(screen_bbox)
        mask_metrics = self.extract_shape_metrics(mask_bbox)
        
        avg_area = (screen_metrics['area'] + mask_metrics['area']) / 2
        avg_aspect = (screen_metrics['aspect'] + mask_metrics['aspect']) / 2
        
        best_class = 0
        best_confidence = 0
        
        for class_id, template in self.class_templates.items():
            area_min, area_max = template['area_range']
            aspect_min, aspect_max = template['aspect_range']
            
            area_match = area_min <= avg_area <= area_max
            aspect_match = aspect_min <= avg_aspect <= aspect_max
            
            if area_match and aspect_match:
                area_confidence = 1.0 - abs(avg_area - (area_min + area_max) / 2) / ((area_max - area_min) / 2 + 1)
                aspect_confidence = 1.0 - abs(avg_aspect - (aspect_min + aspect_max) / 2) / ((aspect_max - aspect_min) / 2 + 1)
                
                confidence = (area_confidence + aspect_confidence) / 2
                
                if confidence > best_confidence:
                    best_confidence = confidence
                    best_class = class_id
        
        return best_class, max(0, min(1, best_confidence))


class BlobSynchronizationSystem:
    """Master system coordinating dual-screenshot alignment and classification"""
    
    def __init__(self, region: dict, capture_interval: float = 0.25):
        self.capture_system = DualScreenshotCapture(region, capture_interval)
        self.alignment_engine = BlobAlignmentEngine()
        self.sync_verifier = BlobSyncVerifier()
        self.class_assigner = ShapeBasedClassAssigner()
        
        self.qualified_blobs = []
        self.previous_qualified = []
        self.sync_stats = {
            'total_captures': 0,
            'successful_matches': 0,
            'verified_blobs': 0,
            'avg_sync_quality': 0.0
        }
    
    def process_frame(self, frame: np.ndarray, motion_mask: np.ndarray) -> List[Dict]:
        """Main processing pipeline"""
        
        capture_data = self.capture_system.capture_dual_frames(frame, motion_mask)
        
        if capture_data is None:
            return self.qualified_blobs
        
        self.sync_stats['total_captures'] += 1
        
        try:
            aligned_screen, aligned_mask = self.alignment_engine.align_frames(
                capture_data['screen_frame'],
                capture_data['mask_frame']
            )
            
            screen_blobs = self.alignment_engine.extract_blob_centroids(
                cv2.cvtColor(aligned_screen, cv2.COLOR_BGR2GRAY)
            )
            mask_blobs = self.alignment_engine.extract_blob_centroids(
                cv2.cvtColor(aligned_mask, cv2.COLOR_BGR2GRAY)
            )
            
            matched_blobs = self.sync_verifier.match_blobs(screen_blobs, mask_blobs)
            
            if matched_blobs:
                self.sync_stats['successful_matches'] += 1
            
            qualified = []
            for match in matched_blobs:
                is_moving = self.sync_verifier.verify_motion_sync(match, self.previous_qualified)
                
                if is_moving:
                    class_id, confidence = self.class_assigner.assign_class(
                        match['screen_bbox'],
                        match['mask_bbox']
                    )
                    
                    qualified_blob = {
                        'x': match['screen_bbox'][0],
                        'y': match['screen_bbox'][1],
                        'w': match['screen_bbox'][2],
                        'h': match['screen_bbox'][3],
                        'area': match['screen_bbox'][2] * match['screen_bbox'][3],
                        'class_id': class_id,
                        'class_confidence': confidence,
                        'sync_quality': match['sync_quality'],
                        'motion_pixels': match.get('motion_pixels', 0),
                        'verified': True,
                        'timestamp': capture_data['timestamp']
                    }
                    
                    qualified.append(qualified_blob)
                    self.sync_stats['verified_blobs'] += 1
            
            if qualified:
                sync_qualities = [b['sync_quality'] for b in qualified]
                self.sync_stats['avg_sync_quality'] = np.mean(sync_qualities)
            
            self.previous_qualified = qualified
            self.qualified_blobs = qualified
            
        except Exception as e:
            pass
        
        return self.qualified_blobs
    
    def get_stats(self) -> Dict:
        """Get synchronization statistics"""
        return self.sync_stats.copy()