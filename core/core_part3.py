"""
Core Part 3: Factory Manager
Manages factory lifecycle, monitoring, and cleanup
"""
import os
import time
import json
import threading
from pathlib import Path

class FactoryManager:
    def __init__(self):
        self.active_factories = {}
        self.factory_history = []
        self.monitoring = False
        self.max_factories = 50
        self.factory_timeout = 300  # 5 minutes
        
    def start_monitoring(self):
        """Start factory monitoring thread"""
        self.monitoring = True
        monitor_thread = threading.Thread(target=self.monitor_factories)
        monitor_thread.daemon = True
        monitor_thread.start()
        print("Factory monitoring started")
    
    def stop_monitoring(self):
        """Stop factory monitoring"""
        self.monitoring = False
        print("Factory monitoring stopped")
    
    def register_factory(self, factory_id, factory_info):
        """Register a new factory"""
        if len(self.active_factories) >= self.max_factories:
            print(f"WARNING: Factory limit reached ({self.max_factories}), rejecting {factory_id}")
            return False
        
        self.active_factories[factory_id] = {
            **factory_info,
            "registered_time": time.time(),
            "last_heartbeat": time.time(),
            "status": "active"
        }
        
        print(f"Factory {factory_id} registered")
        return True
    
    def unregister_factory(self, factory_id, reason="completed"):
        """Unregister a factory"""
        if factory_id in self.active_factories:
            factory_info = self.active_factories[factory_id]
            
            # Move to history
            self.factory_history.append({
                **factory_info,
                "end_time": time.time(),
                "reason": reason
            })
            
            del self.active_factories[factory_id]
            print(f"Factory {factory_id} unregistered: {reason}")
            return True
        
        return False
    
    def heartbeat_factory(self, factory_id):
        """Update factory heartbeat"""
        if factory_id in self.active_factories:
            self.active_factories[factory_id]["last_heartbeat"] = time.time()
            return True
        return False
    
    def monitor_factories(self):
        """Monitor factory health and cleanup"""
        while self.monitoring:
            current_time = time.time()
            
            # Check for expired factories
            expired_factories = []
            for factory_id, factory_info in self.active_factories.items():
                
                # Check timeout
                age = current_time - factory_info["registered_time"]
                if age > self.factory_timeout:
                    expired_factories.append((factory_id, "timeout"))
                    continue
                
                # Check heartbeat (if factory supports it)
                last_heartbeat = factory_info.get("last_heartbeat", factory_info["registered_time"])
                if current_time - last_heartbeat > 60:  # 1 minute without heartbeat
                    expired_factories.append((factory_id, "no_heartbeat"))
            
            # Clean up expired factories
            for factory_id, reason in expired_factories:
                self.cleanup_factory(factory_id, reason)
            
            # Status report
            if self.active_factories:
                print(f"Active factories: {len(self.active_factories)}")
                for factory_id, info in self.active_factories.items():
                    age = int(current_time - info["registered_time"])
                    print(f"   {factory_id}: {info.get('module', 'unknown')} ({age}s old)")
            
            time.sleep(30)  # Check every 30 seconds
    
    def cleanup_factory(self, factory_id, reason):
        """Clean up a specific factory"""
        if factory_id not in self.active_factories:
            return False
        
        factory_info = self.active_factories[factory_id]
        factory_location = factory_info.get("location", ".")
        factory_path = os.path.join(factory_location, factory_id)
        
        try:
            # Remove factory files
            if os.path.exists(factory_path):
                import shutil
                shutil.rmtree(factory_path)
                print(f"Removed factory directory: {factory_path}")
            
            # Unregister factory
            self.unregister_factory(factory_id, reason)
            
            return True
            
        except Exception as e:
            print(f"ERROR: Error cleaning up factory {factory_id}: {e}")
            return False
    
    def get_factory_stats(self):
        """Get factory statistics"""
        current_time = time.time()
        
        stats = {
            "active_count": len(self.active_factories),
            "total_processed": len(self.factory_history),
            "max_capacity": self.max_factories,
            "utilization": len(self.active_factories) / self.max_factories * 100
        }
        
        # Age distribution
        ages = []
        for factory_info in self.active_factories.values():
            age = current_time - factory_info["registered_time"]
            ages.append(age)
        
        if ages:
            stats["avg_age"] = sum(ages) / len(ages)
            stats["oldest_factory"] = max(ages)
        else:
            stats["avg_age"] = 0
            stats["oldest_factory"] = 0
        
        return stats
    
    def emergency_shutdown(self):
        """Emergency shutdown - cleanup all factories"""
        print("Emergency shutdown initiated")
        
        factory_ids = list(self.active_factories.keys())
        for factory_id in factory_ids:
            self.cleanup_factory(factory_id, "emergency_shutdown")
        
        self.stop_monitoring()
        print("All factories cleaned up")

if __name__ == "__main__":
    manager = FactoryManager()
    manager.start_monitoring()
    
    # Test factory registration
    test_factory = {
        "factory_id": "test_factory_001",
        "module": "test_module",
        "trigger_id": "001",
        "ant_id": "ANT_TEST",
        "location": "."
    }
    
    manager.register_factory("test_factory_001", test_factory)
    
    # Keep running for testing
    try:
        while True:
            stats = manager.get_factory_stats()
            print(f"Factory Stats: {stats}")
            time.sleep(10)
    except KeyboardInterrupt:
        manager.emergency_shutdown()
