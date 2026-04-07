"""
Core Part 1: Signal Processor
Handles incoming signals from ants and validates them
"""
import time
import json

class SignalProcessor:
    def __init__(self):
        self.signal_types = {
            "REQUEST_MODULE": self.process_module_request,
            "COLLISION": self.process_collision,
            "ANT_SPAWNED": self.process_ant_spawn,
            "ANT_DIED": self.process_ant_death,
            "FACTORY_COMPLETE": self.process_factory_completion
        }
        
    def validate_signal(self, signal):
        """Validate signal format and content"""
        try:
            parts = signal.split(":")
            if len(parts) < 3:
                return False, "Invalid signal format"
            
            ant_id = parts[0]
            signal_type = parts[1]
            
            if not ant_id.startswith("ANT_"):
                return False, "Invalid ant ID format"
                
            if signal_type not in self.signal_types:
                return False, f"Unknown signal type: {signal_type}"
            
            return True, "Valid signal"
            
        except Exception as e:
            return False, f"Signal validation error: {e}"
    
    def process_signal(self, signal):
        """Process a validated signal"""
        is_valid, message = self.validate_signal(signal)
        
        if not is_valid:
            print(f"ERROR: Invalid signal rejected: {message}")
            return None
            
        parts = signal.split(":")
        signal_type = parts[1]
        
        # Route to appropriate processor
        processor = self.signal_types.get(signal_type)
        if processor:
            return processor(parts)
        
        return None
    
    def process_module_request(self, signal_parts):
        """Process module request from ant"""
        ant_id = signal_parts[0]
        trigger_id = signal_parts[2]
        location = signal_parts[3]
        
        return {
            "type": "MODULE_REQUEST",
            "ant_id": ant_id,
            "trigger_id": trigger_id,
            "location": location,
            "timestamp": time.time()
        }
    
    def process_collision(self, signal_parts):
        """Process collision report"""
        ant_id = signal_parts[0]
        location = signal_parts[2]
        
        return {
            "type": "COLLISION",
            "ant_id": ant_id,
            "location": location,
            "timestamp": time.time()
        }
    
    def process_ant_spawn(self, signal_parts):
        """Process ant spawn notification"""
        ant_id = signal_parts[0]
        location = signal_parts[2]
        
        return {
            "type": "ANT_SPAWN",
            "ant_id": ant_id,
            "location": location,
            "timestamp": time.time()
        }
    
    def process_ant_death(self, signal_parts):
        """Process ant death notification"""
        ant_id = signal_parts[0]
        reason = signal_parts[2] if len(signal_parts) > 2 else "unknown"
        
        return {
            "type": "ANT_DEATH",
            "ant_id": ant_id,
            "reason": reason,
            "timestamp": time.time()
        }
    
    def process_factory_completion(self, signal_parts):
        """Process factory completion notification"""
        factory_id = signal_parts[0]
        result = signal_parts[2] if len(signal_parts) > 2 else "completed"
        
        return {
            "type": "FACTORY_COMPLETE",
            "factory_id": factory_id,
            "result": result,
            "timestamp": time.time()
        }

if __name__ == "__main__":
    processor = SignalProcessor()
    
    # Test signals
    test_signals = [
        "ANT_123:REQUEST_MODULE:001:C:/test/path",
        "ANT_456:COLLISION:ANT_789:C:/test/path",
        "INVALID_SIGNAL",
        "ANT_999:ANT_SPAWNED:C:/spawn/location"
    ]
    
    for signal in test_signals:
        print(f"Processing: {signal}")
        result = processor.process_signal(signal)
        print(f"Result: {result}\n")
