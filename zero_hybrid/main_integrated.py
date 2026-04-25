"""
🎯 ZERO HYBRID v5.0 - SYNCHRONIZED MOTION-BASED DETECTION
With dual-window overlay, blob motion sync validation, and fullscreen aggression display
"""

import cv2
import numpy as np
import mss
import time
import pyautogui
import json
from collections import deque
from pathlib import Path

from synchronized_detector import DualWindowCapture, OverlayAlignment, SyncMotionClassifier
from radar_legend import RadarLegend
from ocr_scoring_system import OCRScoringSystem, MultiClassFishClassifier, BulletConservationManager


# =========================
# MOTION DETECTION ENGINE
# =========================
class MotionDetector:
    """Detects only moving pixels using frame differencing"""
    
    def __init__(self, width, height, adapt_rate=5):
        self.width = width
        self.height = height
        self.adapt_rate = adapt_rate
        self.prev_frame = None
        self.motion_history = deque(maxlen=60)
        self.base_threshold = 15
        self.target_brightness = 127
        self.current_brightness = 127
        
    def detect_motion(self, frame):
        """Pure frame differencing for motion detection"""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        if self.prev_frame is None:
            self.prev_frame = gray
            return np.zeros_like(gray)
        
        diff = cv2.absdiff(self.prev_frame, gray)
        self.prev_frame = gray.copy()
        
        _, motion_mask = cv2.threshold(diff, self.base_threshold, 255, cv2.THRESH_BINARY)
        
        motion_pixels = np.count_nonzero(motion_mask)
        self.motion_history.append(motion_pixels)
        
        return motion_mask
    
    def adapt_threshold(self, motion_mask):
        """Auto-adapt threshold to find middle gray"""
        motion_pixels = motion_mask > 0
        
        if np.any(motion_pixels):
            self.current_brightness = np.mean(self.prev_frame[motion_pixels])
            delta = (self.target_brightness - self.current_brightness) * (self.adapt_rate / 100.0)
            self.base_threshold = max(5, self.base_threshold + delta)


# =========================
# CHROME WINDOW DETECTION
# =========================
def get_chrome_region():
    """Auto-detect Chrome window and get right-half region"""
    try:
        import win32gui
        
        def enum_windows(hwnd, results):
            if win32gui.IsWindowVisible(hwnd) and 'chrome' in win32gui.GetWindowText(hwnd).lower():
                results.append(hwnd)
        
        results = []
        win32gui.EnumWindows(enum_windows, results)
        
        if results:
            hwnd = results[0]
            rect = win32gui.GetWindowRect(hwnd)
            left, top, right, bottom = rect
            width = right - left
            height = bottom - top
            
            return {
                "left": left + width // 2,
                "top": top,
                "width": width // 2,
                "height": height
            }
    except:
        pass
    
    # Fallback
    sct = mss.mss()
    monitor = sct.monitors[1]
    return {
        "left": monitor["width"] // 2,
        "top": 0,
        "width": monitor["width"] // 2,
        "height": monitor["height"]
    }


# =========================
# WINDOW MANAGER
# =========================
class WindowManager:
    """Manages GUI windows with positioning"""
    
    def __init__(self):
        self.windows = {}
        screen_w, screen_h = pyautogui.size()
        self.screen_w = screen_w
        self.screen_h = screen_h
    
    def create(self, name, x, y, width=500, height=500):
        cv2.namedWindow(name, cv2.WINDOW_NORMAL)
        cv2.resizeWindow(name, width, height)
        cv2.moveWindow(name, x, y)
        self.windows[name] = (x, y, width, height)
        return name
    
    def show(self, name, image):
        if image is not None and image.size > 0:
            cv2.imshow(name, image)


# =========================
# MAIN APPLICATION
# =========================
def main():
    print("🎮 ZERO HYBRID v5.0 - SYNCHRONIZED DETECTION")
    print("=" * 70)
    print("✨ Features: Dual-window sync, blob motion validation, fullscreen aggression")
    print("=" * 70)
    
    # Setup
    region = get_chrome_region()
    print(f"📍 Capture region: {region}")
    
    sct = mss.mss()
    wm = WindowManager()
    
    # Initialize detection systems
    motion_detector = MotionDetector(region["width"], region["height"])
    capture = DualWindowCapture(region, capture_interval=0.25)
    alignment = OverlayAlignment()
    classifier = SyncMotionClassifier()
    
    # Initialize learning and radar
    ocr_system = OCRScoringSystem()
    classifier_system = MultiClassFishClassifier()
    bullet_manager = BulletConservationManager(cost_per_shot=1.0)
    radar_legend = RadarLegend()
    
    # Create windows
    wm.create("MAIN VIEW", 50, 50, 900, 700)
    wm.create("MOTION MASK", 1000, 50, 500, 400)
    wm.create("OVERLAY ALIGNMENT", 1000, 500, 500, 400)
    wm.create("RADAR", 50, 800, 400, 400)
    wm.create("LEGEND", 500, 800, 300, 400)
    
    # Control parameters
    fire_aggression = 0.5
    last_capture_time = time.time()
    capture_interval = 0.25
    
    print("🎯 System initialized")
    print("🔴 Controls: Q=quit, +=aggressive, -=conservative")
    print("=" * 70)
    
    frame_count = 0
    start_time = time.time()
    last_sync_check = time.time()
    
    try:
        while True:
            # Synchronized capture every 0.25 seconds
            current_time = time.time()
            
            if current_time - last_capture_time >= capture_interval:
                # Capture raw screen
                screenshot = np.array(sct.grab(region))
                screen = cv2.cvtColor(screenshot, cv2.COLOR_BGRA2BGR)
                
                if screen is None or screen.size == 0:
                    print("⚠️ Frame capture failed")
                    time.sleep(0.1)
                    continue
                
                # Generate motion mask
                motion_mask = motion_detector.detect_motion(screen)
                motion_detector.adapt_threshold(motion_mask)
                
                # Denoise motion mask
                kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
                motion_mask = cv2.morphologyEx(motion_mask, cv2.MORPH_CLOSE, kernel, iterations=1)
                
                # === BLOB SYNC VALIDATION ===
                # Find blobs present in BOTH mask and screen (motion sync)
                sync_blobs = alignment.find_blob_intersections(screen, motion_mask)
                
                if not sync_blobs:
                    frame_count += 1
                    continue
                
                # Classify sync-validated blobs
                fish_list = classifier.track_fish(sync_blobs, screen)
                
                # === VISUALIZATION ===
                vis_main = screen.copy()
                
                # Draw all sync-validated blobs
                for fish in fish_list:
                    x, y, w, h = fish['box']
                    cx, cy = fish['center']
                    
                    # Color by class
                    class_info = radar_legend.get_class_info(fish['class'])
                    color = class_info['color']
                    
                    # Draw box
                    cv2.rectangle(vis_main, (x, y), (x + w, y + h), color, 2)
                    
                    # Draw center dot
                    cv2.circle(vis_main, (cx, cy), 6, color, -1)
                    cv2.circle(vis_main, (cx, cy), 6, (255, 255, 255), 1)
                    
                    # Label with class and sync confidence
                    label = f"Class:{fish['class']} Sync:{fish['sync_confidence']:.0%}"
                    cv2.putText(vis_main, label, (x, y - 5),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1)
                
                # Draw stats overlay
                fps = frame_count / (time.time() - start_time + 0.001)
                sync_count = len(fish_list)
                stats = f"FPS:{fps:.1f} | Sync Blobs:{sync_count} | AGG:{fire_aggression:.0%}"
                cv2.putText(vis_main, stats, (10, 30),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
                
                # Add fullscreen aggression meter
                vis_main = radar_legend.draw_fullscreen_aggression(vis_main, fire_aggression, 'top-right')
                
                wm.show("MAIN VIEW", vis_main)
                
                # === OVERLAY VISUALIZATION ===
                overlay_vis = alignment.overlay_mask_on_screen(screen, motion_mask, alpha=0.4)
                overlay_vis = alignment.draw_intersections(overlay_vis, sync_blobs)
                wm.show("OVERLAY ALIGNMENT", overlay_vis)
                
                # === MOTION MASK ===
                mask_vis = cv2.cvtColor(motion_mask, cv2.COLOR_GRAY2BGR)
                wm.show("MOTION MASK", mask_vis)
                
                # === RADAR ===
                radar_size = 350
                radar = np.zeros((radar_size, radar_size, 3), dtype=np.uint8)
                
                # Scale factors
                scale_x = radar_size / screen.shape[1]
                scale_y = radar_size / screen.shape[0]
                
                # Draw fish
                radar_legend.draw_fish_class_indicator(radar, fish_list, scale_x, scale_y)
                
                # Draw aggression meter
                radar_legend.draw_aggression_indicator(radar, fire_aggression, radar_size)
                
                wm.show("RADAR", radar)
                
                # === LEGEND ===
                legend = radar_legend.draw_legend_panel(width=280, height=400)
                wm.show("LEGEND", legend)
                
                last_capture_time = current_time
            
            # === INPUT HANDLING ===
            key = cv2.waitKey(10) & 0xFF
            
            if key == ord('q'):
                break
            elif key == ord('+') or key == ord('='):
                fire_aggression = min(1.0, fire_aggression + 0.1)
                print(f"📈 Aggression: {fire_aggression:.0%}")
            elif key == ord('-') or key == ord('_'):
                fire_aggression = max(0.0, fire_aggression - 0.1)
                print(f"📉 Aggression: {fire_aggression:.0%}")
            
            frame_count += 1
    
    except KeyboardInterrupt:
        print("\n⏹️ Stopped by user")
    finally:
        cv2.destroyAllWindows()
        print("✅ System shutdown complete")


if __name__ == "__main__":
    main()
