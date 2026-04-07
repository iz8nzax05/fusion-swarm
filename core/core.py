"""
Fusion Swarm Core System
Main coordinator that receives signals from ants and dispatches modules
"""
import os
import time
import threading
from queue import Queue
import json

class FusionCore:
    def __init__(self):
        self.signal_queue = Queue()
        self.active_ants = {}
        self.active_factories = {}
        self.running = False
        self.signal_file = "ant_signals.txt"
        
        # Load the 3 core parts
        self.core_parts = {
            1: "core_part1.py",  # Signal processor
            2: "core_part2.py",  # Module dispatcher  
            3: "core_part3.py"   # Factory manager
        }
        
        print("Fusion Core initialized")
        print(f"Monitoring signal file: {self.signal_file}")
    
    def start(self):
        """Start the core system"""
        self.running = True
        print("Core system starting...")
        
        # Start signal monitoring thread
        signal_thread = threading.Thread(target=self.monitor_signals)
        signal_thread.daemon = True
        signal_thread.start()
        
        # Start main processing loop
        self.main_loop()
    
    def monitor_signals(self):
        """Monitor the signal file for ant communications"""
        while self.running:
            if os.path.exists(self.signal_file):
                try:
                    with open(self.signal_file, 'r') as f:
                        signals = f.readlines()
                    
                    if signals:
                        # Process each signal
                        for signal in signals:
                            signal = signal.strip()
                            if signal:
                                self.process_signal(signal)
                        
                        # Clear processed signals
                        open(self.signal_file, 'w').close()
                        
                except Exception as e:
                    print(f"ERROR: Error reading signals: {e}")
            
            time.sleep(1)  # Check every second
    
    def process_signal(self, signal):
        """Process a signal from an ant - supports JSON format (new) and colon format (old)"""
        try:
            # Try JSON format first (new signal-only system)
            try:
                signal_data = json.loads(signal)
                ant_id = signal_data.get("ant_id", "")
                signal_type = signal_data.get("signal_type", "")
                data = signal_data.get("data", "")
                location = signal_data.get("location", "")
                state = signal_data.get("state", "")
                
                # Parse data if it's JSON string
                try:
                    if data:
                        parsed_data = json.loads(data)
                        if isinstance(parsed_data, dict):
                            data = parsed_data
                except:
                    pass  # data is already a string or not JSON
                
            except json.JSONDecodeError:
                # Fallback to old colon-separated format for backwards compatibility
                parts = signal.split(":")
                if len(parts) < 3:
                    return
                    
                ant_id = parts[0]
                signal_type = parts[1]
                data = parts[2] if len(parts) > 2 else ""
                location = parts[3] if len(parts) > 3 else ""
                state = "unknown"
            
            if not ant_id or not signal_type:
                return
            
            # Track active ants
            if signal_type == "ANT_SPAWNED":
                self.active_ants[ant_id] = {
                    "location": location,
                    "state": state,
                    "spawned_at": time.time()
                }
                self.register_ant(ant_id, location)
                print(f"Ant spawned: {ant_id} at {location}")
                
            elif signal_type == "ANT_DIED":
                if ant_id in self.active_ants:
                    del self.active_ants[ant_id]
                reason = data if isinstance(data, str) else data.get("reason", "") if isinstance(data, dict) else ""
                self.unregister_ant(ant_id)
                print(f"Ant died: {ant_id} ({reason}) at {location}")
            
            elif signal_type == "REQUEST_MODULE":
                # Parse trigger_id from data
                trigger_id = data if isinstance(data, str) else data.get("trigger_id", "") if isinstance(data, dict) else ""
                if not trigger_id and isinstance(data, dict):
                    trigger_id = data.get("trigger_id", "")
                print(f"Signal received: {ant_id} -> {signal_type} -> Trigger {trigger_id} at {location}")
                self.dispatch_module(ant_id, trigger_id, location)
                    
            elif signal_type == "COLLISION":
                print(f"Signal received: {ant_id} -> {signal_type} at {location}")
                self.handle_collision(ant_id, location)
            
            elif signal_type in ["FILE_PROCESSED", "TARGET_FOUND", "WORK_COMPLETE"]:
                # Log work signals
                print(f"Signal received: {ant_id} -> {signal_type} at {location}")
                # Core can process these if needed
                    
        except Exception as e:
            print(f"ERROR: Error processing signal '{signal}': {e}")
    
    def dispatch_module(self, ant_id, trigger_id, location):
        """Send appropriate module to handle the trigger"""
        print(f"Dispatching module {trigger_id} to {location} for ant {ant_id}")
        
        try:
            # Create factory directory and files (simple version)
            factory_id = f"factory_{trigger_id}_{ant_id}_{int(time.time())}"
            factory_path = os.path.join(location, factory_id)
            
            # Make sure location exists
            if not os.path.exists(location):
                print(f"WARNING: Location {location} does not exist")
                return
            
            os.makedirs(factory_path, exist_ok=True)
            
            # Create simple factory info
            factory_info = {
                "factory_id": factory_id,
                "trigger_id": trigger_id,
                "ant_id": ant_id,
                "location": location,
                "created": time.time()
            }
            
            info_file = os.path.join(factory_path, "factory_info.json")
            with open(info_file, 'w') as f:
                json.dump(factory_info, f, indent=2)
            
            # Track factory
            self.active_factories[factory_id] = factory_info
            
            print(f"Factory {factory_id} deployed at {factory_path}")
            
        except Exception as e:
            print(f"ERROR: Failed to dispatch module: {e}")
    
    def register_ant(self, ant_id, location):
        """Register a new ant in the system"""
        self.active_ants[ant_id] = {
            "location": location,
            "spawned": time.time(),
            "last_activity": time.time()
        }
        print(f"Ant {ant_id} registered at {location}")
    
    def unregister_ant(self, ant_id):
        """Remove ant from active registry"""
        if ant_id in self.active_ants:
            del self.active_ants[ant_id]
            print(f"Ant {ant_id} removed from registry")
    
    def handle_collision(self, ant_id, location):
        """Handle ant collision scenarios"""
        print(f"Collision detected: Ant {ant_id} at {location}")
        # Collision resolution logic would go here
    
    def main_loop(self):
        """Main processing loop"""
        try:
            while self.running:
                # Display system status
                print(f"\nSystem Status:")
                print(f"   Active Ants: {len(self.active_ants)}")
                print(f"   Active Factories: {len(self.active_factories)}")
                
                # Clean up old factories (demo cleanup after 30s)
                current_time = time.time()
                expired_factories = []
                for factory_id, factory_info in self.active_factories.items():
                    if current_time - factory_info["started"] > 30:
                        expired_factories.append(factory_id)
                
                for factory_id in expired_factories:
                    del self.active_factories[factory_id]
                    print(f"Factory {factory_id} cleaned up")
                
                time.sleep(5)  # Status update every 5 seconds
                
        except KeyboardInterrupt:
            print("\nCore system shutting down...")
            self.running = False

if __name__ == "__main__":
    core = FusionCore()
    core.start()
