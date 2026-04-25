"""
PRIORITY SELECTOR - v7.0
Target priority selection system
"""

class PrioritySelector:
    """Selects priority targets"""
    
    def __init__(self, fish_memory, shot_tracker):
        self.fish_memory = fish_memory
        self.shot_tracker = shot_tracker
    
    def select_target(self, fishes):
        """Select priority target"""
        if not fishes:
            return None
        
        synced = [f for f in fishes if f.sync_verified]
        if synced:
            return max(synced, key=lambda f: f.area)
        
        return max(fishes, key=lambda f: f.area)