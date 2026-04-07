"""
Ant Spawner - Creates and deploys ants into the test environment
"""
import os
import time
import random
import subprocess
import threading

class AntSpawner:
    def __init__(self):
        self.spawned_ants = {}
        self.spawn_locations = []
        self.max_ants = 10
        self.ant_template = "ant_template.py"
        
    def find_spawn_locations(self, base_path="test_environment"):
        """Find suitable locations to spawn ants"""
        spawn_points = []
        
        if not os.path.exists(base_path):
            print(f"ERROR: Test environment not found: {base_path}")
            return []
        
        # Get top-level directories as spawn points
        for item in os.listdir(base_path):
            item_path = os.path.join(base_path, item)
            if os.path.isdir(item_path):
                spawn_points.append(item_path)
        
        # If no subdirectories, use base path
        if not spawn_points:
            spawn_points.append(base_path)
        
        self.spawn_locations = spawn_points
        print(f"Found {len(spawn_points)} spawn locations")
        return spawn_points
    
    def generate_ant_id(self):
        """Generate unique ant ID"""
        timestamp = int(time.time())
        random_part = random.randint(1000, 9999)
        return f"ANT_{timestamp}_{random_part}"
    
    def create_ant_file(self, ant_id, spawn_location):
        """Create an individual ant file"""
        ant_script = f'''"""
Fusion Swarm Ant - {ant_id}
Spawned at: {spawn_location}
"""
import os
import time
import random
import glob
import subprocess

class Ant:
    def __init__(self):
        self.id = "{ant_id}"
        self.spawn_location = r"{os.path.abspath(spawn_location)}"
        self.current_location = r"{os.path.abspath(spawn_location)}"
        self.last_activity = time.time()
        self.inactivity_timeout = 30
        self.state = "SPAWNED"
        self.alive = True
        self.signal_file = "ant_signals.txt"
        self.project_root = self.find_project_root(self.spawn_location)
        self.script_path = os.path.abspath(__file__)
        
        # Change to spawn location directory
        try:
            os.chdir(self.spawn_location)
            self.current_location = os.getcwd()
        except Exception as e:
            print(f"ERROR {{self.id}}: Failed to change directory: {{e}}")
        
        print(f"Ant {{self.id}} spawned at {{self.current_location}}")
        self.send_signal("ANT_SPAWNED", self.current_location)
    
    def find_project_root(self, start_path):
        """Locate project root (directory containing core.py)."""
        current = start_path
        max_levels = 15
        levels = 0
        while current and levels < max_levels:
            if os.path.exists(os.path.join(current, "core.py")):
                return current
            parent = os.path.dirname(current)
            if parent == current:
                break
            current = parent
            levels += 1
        return None
    
    def send_signal(self, signal_type, data=""):
        """Send signal to core system"""
        # Build signal based on type
        if signal_type == "REQUEST_MODULE":
            # Format: ant_id:REQUEST_MODULE:trigger_id:location
            signal = f"{{self.id}}:{{signal_type}}:{{data}}:{{self.current_location}}"
        elif signal_type == "ANT_SPAWNED":
            # Format: ant_id:ANT_SPAWNED:location:location (location duplicated for compatibility)
            signal = f"{{self.id}}:{{signal_type}}:{{data}}:{{self.current_location}}"
        elif signal_type == "ANT_DIED":
            # Format: ant_id:ANT_DIED:reason:location
            signal = f"{{self.id}}:{{signal_type}}:{{data}}:{{self.current_location}}"
        else:
            signal = f"{{self.id}}:{{signal_type}}:{{data}}:{{self.current_location}}"
        
        try:
            # Find the signal file (go up to project root)
            signal_path = self.signal_file
            current_dir = os.getcwd()  # Use current working directory
            
            # Look for signal file in parent directories (max 10 levels up)
            max_levels = 10
            levels_checked = 0
            while not os.path.exists(os.path.join(current_dir, signal_path)):
                parent = os.path.dirname(current_dir)
                if parent == current_dir or levels_checked >= max_levels:  # Reached root or max depth
                    break
                current_dir = parent
                levels_checked += 1
            
            signal_file_path = os.path.join(current_dir, signal_path)
            
            # Create file if it doesn't exist
            with open(signal_file_path, "a") as f:
                f.write(signal + "\\n")
            
            print(f"{{self.id}}: Sent signal {{signal_type}}")
            
        except Exception as e:
            print(f"ERROR {{self.id}}: Failed to send signal: {{e}}")
    
    def scan_directory(self):
        """Scan current directory for triggers"""
        try:
            files = os.listdir(self.current_location)
            triggers_found = []
            
            # Simple trigger detection
            for file in files:
                file_path = os.path.join(self.current_location, file)
                
                if os.path.isfile(file_path):
                    # Trigger 1: Large files (>1MB)
                    try:
                        size = os.path.getsize(file_path)
                        if size > 1000000:
                            triggers_found.append("001")
                    except:
                        pass
                    
                    # Trigger 2: Target file found
                    if file.lower() == "pass.txt":
                        triggers_found.append("002")
                        print(f"{{self.id}}: FOUND TARGET FILE!")
            
            # Trigger 3: Empty directory
            if len(files) == 0:
                triggers_found.append("003")
            
            # Send signals for found triggers
            for trigger in triggers_found:
                self.send_signal("REQUEST_MODULE", trigger)
            
            return len(triggers_found) > 0
            
        except Exception as e:
            print(f"ERROR {{self.id}}: Error scanning directory: {{e}}")
            return False
    
    def find_next_directory(self):
        """Find next directory to explore (depth-first)"""
        try:
            items = os.listdir(self.current_location)
            subdirs = [item for item in items if os.path.isdir(os.path.join(self.current_location, item))]
            
            # Filter out ant directories and factories
            valid_dirs = []
            for subdir in subdirs:
                if not subdir.startswith("ANT_") and not subdir.startswith("factory_"):
                    subdir_path = os.path.join(self.current_location, subdir)
                    
                    # Check for other ants
                    ant_markers = glob.glob(os.path.join(subdir_path, "ANT_*"))
                    if not ant_markers:
                        valid_dirs.append(subdir)
            
            if valid_dirs:
                # Choose first available directory (depth-first)
                chosen_dir = valid_dirs[0]
                new_location = os.path.join(self.current_location, chosen_dir)
                return new_location
            
            return None
            
        except Exception as e:
            print(f"ERROR {{self.id}}: Error finding next directory: {{e}}")
            return None
    
    def move_to_directory(self, new_location):
        """Move to new directory"""
        try:
            # Create ant marker in new location
            marker_file = os.path.join(new_location, f"{{self.id}}_marker.txt")
            with open(marker_file, "w") as f:
                f.write(f"Ant {{self.id}} was here at {{time.time()}}")
            
            # Remove old marker
            old_marker = os.path.join(self.current_location, f"{{self.id}}_marker.txt")
            if os.path.exists(old_marker):
                os.remove(old_marker)
            
            os.chdir(new_location)
            self.current_location = os.getcwd()
            print(f"{{self.id}}: Moved to {{new_location}}")
            return True
            
        except Exception as e:
            print(f"ERROR {{self.id}}: Error moving to {{new_location}}: {{e}}")
            return False
    
    def check_inactivity(self):
        """Check if ant should die from inactivity"""
        if time.time() - self.last_activity > self.inactivity_timeout:
            print(f"{{self.id}}: Died from inactivity")
            self.send_signal("ANT_DIED", "inactivity")
            self.self_destruct()
            return True
        return False
    
    def request_kill(self):
        """Request the kill_ant utility to remove this ant file."""
        if not self.project_root:
            return
        kill_script = os.path.join(self.project_root, "kill_ant.py")
        if not os.path.exists(kill_script):
            return
        try:
            subprocess.Popen([
                "python",
                kill_script,
                self.id,
                self.script_path,
                self.current_location
            ])
        except Exception as e:
            print(f"ERROR {{self.id}}: Failed to request kill: {{e}}")
    
    def self_destruct(self):
        """Clean up and terminate ant"""
        try:
            # Remove marker file
            marker_file = os.path.join(self.current_location, f"{{self.id}}_marker.txt")
            if os.path.exists(marker_file):
                os.remove(marker_file)
            
            self.alive = False
            print(f"{{self.id}}: Self-destructed")
            
            # Request deletion of ant script
            self.request_kill()
            
        except Exception as e:
            print(f"ERROR {{self.id}}: Error during self-destruct: {{e}}")
    
    def run(self):
        """Main ant lifecycle"""
        while self.alive:
            try:
                # Check for death
                if self.check_inactivity():
                    break
                
                # Scan current location
                activity_found = self.scan_directory()
                if activity_found:
                    self.last_activity = time.time()
                
                # Try to move deeper
                next_location = self.find_next_directory()
                if next_location:
                    if self.move_to_directory(next_location):
                        self.last_activity = time.time()
                else:
                    # No more directories, ant has completed its mission
                    print(f"{{self.id}}: Mission complete - no more directories to explore")
                    self.send_signal("ANT_DIED", "mission_complete")
                    self.self_destruct()
                    break
                
                time.sleep(2)  # Ant processing cycle
                
            except Exception as e:
                print(f"ERROR {{self.id}}: Runtime error: {{e}}")
                self.send_signal("ANT_DIED", "error")
                self.self_destruct()
                break

if __name__ == "__main__":
    ant = Ant()
    ant.run()
'''
        
        ant_file = os.path.join(spawn_location, f"{ant_id}.py")
        with open(ant_file, 'w', encoding='utf-8') as f:
            f.write(ant_script)
        
        return ant_file
    
    def spawn_ant(self, spawn_location=None):
        """Spawn a single ant"""
        if len(self.spawned_ants) >= self.max_ants:
            print(f"WARNING: Maximum ants reached ({self.max_ants})")
            return None
        
        if not spawn_location:
            if not self.spawn_locations:
                print("ERROR: No spawn locations available")
                return None
            spawn_location = random.choice(self.spawn_locations)
        
        ant_id = self.generate_ant_id()
        ant_file = self.create_ant_file(ant_id, spawn_location)
        
        # Start ant process
        try:
            process = subprocess.Popen([
                "python", os.path.basename(ant_file)
            ], cwd=spawn_location)
            
            self.spawned_ants[ant_id] = {
                "process": process,
                "file": ant_file,
                "spawn_location": spawn_location,
                "spawn_time": time.time()
            }
            
            print(f"Spawned ant {ant_id} at {spawn_location}")
            return ant_id
            
        except Exception as e:
            print(f"ERROR: Failed to spawn ant {ant_id}: {e}")
            return None
    
    def spawn_multiple_ants(self, count=3):
        """Spawn multiple ants"""
        print(f"Spawning {count} ants...")
        
        spawned = []
        for i in range(count):
            ant_id = self.spawn_ant()
            if ant_id:
                spawned.append(ant_id)
                time.sleep(1)  # Stagger spawning
        
        print(f"Successfully spawned {len(spawned)} ants")
        return spawned
    
    def monitor_ants(self):
        """Monitor ant processes"""
        while True:
            active_ants = []
            
            for ant_id, ant_info in list(self.spawned_ants.items()):
                process = ant_info["process"]
                
                if process.poll() is None:  # Still running
                    active_ants.append(ant_id)
                else:  # Process ended
                    print(f"Ant {ant_id} process ended")
                    # Clean up ant file
                    try:
                        os.remove(ant_info["file"])
                    except:
                        pass
                    del self.spawned_ants[ant_id]
            
            if active_ants:
                print(f"Active ants: {len(active_ants)}")
            else:
                print("All ants have completed their missions")
                break
            
            time.sleep(10)

if __name__ == "__main__":
    spawner = AntSpawner()
    
    # Find spawn locations
    locations = spawner.find_spawn_locations()
    
    if locations:
        # Spawn ants
        spawner.spawn_multiple_ants(3)
        
        # Monitor them
        spawner.monitor_ants()
    else:
        print("ERROR: No valid spawn locations found")
