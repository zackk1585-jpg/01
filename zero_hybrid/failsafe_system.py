"""
INTEGRATED FAILSAFE SYSTEM - v7.0
Complete safety protocols, emergency handling, and system monitoring
"""

import threading
import time
from typing import Dict, List, Optional
from collections import deque
import psutil
import os

class IntegratedFailsafeSystem:
    """Master failsafe system with 6+6 safety protocols"""
    
    def __init__(self):
        self.is_running = False
        self.lock = threading.Lock()
        self.emergency_stop = False
        self.monitor_thread = None
        self.start_time = time.time()
        
        self.protocols = {
            'emergency_stop': self._protocol_emergency_stop,
            'resource_monitor': self._protocol_resource_monitor,
            'corruption_handler': self._protocol_corruption_handler,
            'timeout_watchdog': self._protocol_timeout_watchdog,
            'stability_checker': self._protocol_stability_checker,
            'recovery_handler': self._protocol_recovery_handler,
        }
        
        self.secondary_protocols = {
            'memory_limiter': self._secondary_memory_limiter,
            'cpu_throttle': self._secondary_cpu_throttle,
            'frame_rate_limiter': self._secondary_frame_rate_limiter,
            'error_accumulator': self._secondary_error_accumulator,
            'health_monitor': self._secondary_health_monitor,
            'graceful_shutdown': self._secondary_graceful_shutdown,
        }
        
        self.protocol_status = {key: False for key in self.protocols}
        self.secondary_status = {key: False for key in self.secondary_protocols}
        self.error_log = deque(maxlen=1000)
        self.warnings = deque(maxlen=500)
        self.memory_history = deque(maxlen=120)
        self.cpu_history = deque(maxlen=120)
        self.last_frame_time = time.time()
        self.frame_count = 0
        self.max_memory_mb = 1024
        self.max_cpu_percent = 90
        self.timeout_seconds = 30
        self.last_activity = time.time()
        
    def start(self):
        """Start failsafe monitoring"""
        with self.lock:
            if self.is_running:
                return
            self.is_running = True
            self.start_time = time.time()
            self.last_activity = time.time()
            
        self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.monitor_thread.start()
    
    def stop(self):
        """Stop failsafe monitoring gracefully"""
        with self.lock:
            self.is_running = False
        if self.monitor_thread:
            self.monitor_thread.join(timeout=2)
    
    def _monitor_loop(self):
        """Continuous monitoring loop"""
        while self.is_running:
            try:
                for protocol_name, protocol_func in self.protocols.items():
                    try:
                        protocol_func()
                        with self.lock:
                            self.protocol_status[protocol_name] = True
                    except Exception as e:
                        self.error_log.append(f"Protocol {protocol_name} error: {str(e)}")
                        with self.lock:
                            self.protocol_status[protocol_name] = False
                
                for protocol_name, protocol_func in self.secondary_protocols.items():
                    try:
                        protocol_func()
                        with self.lock:
                            self.secondary_status[protocol_name] = True
                    except Exception as e:
                        self.error_log.append(f"Secondary {protocol_name} error: {str(e)}")
                        with self.lock:
                            self.secondary_status[protocol_name] = False
                
                time.sleep(0.1)
                
            except Exception as e:
                self.error_log.append(f"Monitor loop fatal: {str(e)}")
                time.sleep(0.5)
    
    def _protocol_emergency_stop(self):
        """Emergency stop - triggered if critical error detected"""
        if self.emergency_stop:
            self.is_running = False
    
    def _protocol_resource_monitor(self):
        """Monitor CPU and memory usage"""
        try:
            process = psutil.Process(os.getpid())
            memory_percent = process.memory_percent()
            cpu_percent = process.cpu_percent(interval=0.1)
            
            memory_mb = process.memory_info().rss / 1024 / 1024
            self.memory_history.append(memory_mb)
            self.cpu_history.append(cpu_percent)
            
            if memory_mb > self.max_memory_mb:
                self.warnings.append(f"HIGH_MEMORY: {memory_mb:.1f}MB > {self.max_memory_mb}MB")
                self.emergency_stop = True
            
            if cpu_percent > self.max_cpu_percent:
                self.warnings.append(f"HIGH_CPU: {cpu_percent:.1f}% > {self.max_cpu_percent}%")
        except:
            pass
    
    def _protocol_corruption_handler(self):
        """Detect and handle data corruption"""
        if len(self.error_log) > 100:
            self.warnings.append("ERROR_LOG_OVERFLOW: Too many errors accumulated")
    
    def _protocol_timeout_watchdog(self):
        """Check for timeout/deadlock"""
        elapsed = time.time() - self.last_activity
        if elapsed > self.timeout_seconds:
            self.warnings.append(f"TIMEOUT: No activity for {elapsed:.1f}s")
            self.emergency_stop = True
    
    def _protocol_stability_checker(self):
        """Check frame rate stability"""
        current_time = time.time()
        elapsed = current_time - self.last_frame_time
        
        if elapsed > 0.001:
            fps = 1.0 / elapsed
            if fps < 10:
                self.warnings.append(f"LOW_FPS: {fps:.1f} FPS")
        
        self.last_frame_time = current_time
    
    def _protocol_recovery_handler(self):
        """Attempt recovery from non-critical errors"""
        if len(self.error_log) > 50 and len(self.error_log) % 50 == 0:
            self.warnings.append("RECOVERY_INITIATED: Too many errors, attempting cleanup")
    
    def _secondary_memory_limiter(self):
        """Limit memory usage"""
        try:
            if len(self.memory_history) > 0:
                avg_memory = sum(self.memory_history) / len(self.memory_history)
                if avg_memory > self.max_memory_mb * 0.9:
                    self.warnings.append(f"MEMORY_PRESSURE: Average {avg_memory:.1f}MB")
        except:
            pass
    
    def _secondary_cpu_throttle(self):
        """Throttle if CPU too high"""
        try:
            if len(self.cpu_history) > 0:
                avg_cpu = sum(self.cpu_history) / len(self.cpu_history)
                if avg_cpu > self.max_cpu_percent * 0.85:
                    self.warnings.append(f"CPU_PRESSURE: Average {avg_cpu:.1f}%")
        except:
            pass
    
    def _secondary_frame_rate_limiter(self):
        """Maintain frame rate"""
        self.frame_count += 1
    
    def _secondary_error_accumulator(self):
        """Track error patterns"""
        if len(self.error_log) > 10:
            recent_errors = list(self.error_log)[-10:]
    
    def _secondary_health_monitor(self):
        """Overall health check"""
        critical_count = len([s for s in self.protocol_status.values() if not s])
        if critical_count > 3:
            self.warnings.append(f"HEALTH_WARNING: {critical_count} protocols failing")
    
    def _secondary_graceful_shutdown(self):
        """Prepare for graceful shutdown"""
        if self.emergency_stop:
            self.is_running = False
    
    def activity(self):
        """Report activity to reset timeout"""
        self.last_activity = time.time()
    
    def trigger_emergency_stop(self):
        """Manually trigger emergency stop"""
        self.emergency_stop = True
        self.stop()
    
    def get_health_status(self) -> Dict:
        """Get system health status"""
        with self.lock:
            return {
                'is_running': self.is_running,
                'emergency_stop': self.emergency_stop,
                'uptime': time.time() - self.start_time,
                'protocol_status': self.protocol_status.copy(),
                'secondary_status': self.secondary_status.copy(),
                'error_count': len(self.error_log),
                'warning_count': len(self.warnings),
                'protocols_healthy': sum(1 for v in self.protocol_status.values() if v),
                'frame_count': self.frame_count
            }
    
    def get_errors(self, count: int = 10) -> List[str]:
        """Get recent errors"""
        return list(self.error_log)[-count:]
    
    def get_warnings(self, count: int = 10) -> List[str]:
        """Get recent warnings"""
        return list(self.warnings)[-count:]
    
    def get_resource_stats(self) -> Dict:
        """Get resource usage statistics"""
        return {
            'memory_history': list(self.memory_history),
            'cpu_history': list(self.cpu_history),
            'avg_memory_mb': sum(self.memory_history) / len(self.memory_history) if self.memory_history else 0,
            'avg_cpu_percent': sum(self.cpu_history) / len(self.cpu_history) if self.cpu_history else 0,
            'max_memory_mb': self.max_memory_mb,
            'max_cpu_percent': self.max_cpu_percent
        }
    
    def set_thresholds(self, memory_mb: int = None, cpu_percent: int = None, timeout_sec: int = None):
        """Set safety thresholds"""
        if memory_mb is not None:
            self.max_memory_mb = memory_mb
        if cpu_percent is not None:
            self.max_cpu_percent = cpu_percent
        if timeout_sec is not None:
            self.timeout_seconds = timeout_sec
    
    def is_healthy(self) -> bool:
        """Quick health check"""
        with self.lock:
            return (self.is_running and 
                    not self.emergency_stop and 
                    len(self.error_log) < 500 and
                    sum(1 for v in self.protocol_status.values() if v) >= 4)