"""
Emergent Ant - Territory Division System
One ant starts, splits to cover all folders, 1 ant per folder
SIGNAL-ONLY: No log files, only signals to core
"""
import os
import time
import json
import subprocess
import sys
from datetime import datetime

class EmergentAnt:
    def __init__(self, ant_id=None, assigned_area=None, parent_id=None):
        # Generate ID if not provided
        if not ant_id:
            timestamp = int(time.time() * 1000)  # Milliseconds for uniqueness
            random_part = os.getpid() % 10000
            ant_id = f"ANT_{timestamp}_{random_part}"
        
        self.ant_id = ant_id
        self.assigned_area = assigned_area or os.getcwd()
        self.parent_id = parent_id
        self.current_location = self.assigned_area
        self.state = "SPAWNED"
        self.alive = True
        
        # Change to assigned area
        try:
            os.chdir(self.assigned_area)
            self.current_location = os.getcwd()
        except Exception as e:
            self.send_signal("ERROR", json.dumps({"error": f"Failed to change directory: {e}"}))
        
        # Send spawn signal
        self.send_signal("ANT_SPAWNED", json.dumps({
            "ant_id": self.ant_id,
            "parent_id": self.parent_id,
            "assigned_area": self.assigned_area,
            "location": self.current_location,
            "state": self.state
        }))
    
    def send_signal(self, signal_type, data=""):
        """Send signal to central system - NO FILE LOGGING"""
        # Find project root
        project_root = self.find_project_root()
        if not project_root:
            return False
        
        signal_file = os.path.join(project_root, "ant_signals.txt")
        
        # Enhanced signal format: JSON line (easier to parse, handles special chars)
        signal_data = {
            "ant_id": self.ant_id,
            "signal_type": signal_type,
            "data": data if isinstance(data, str) else (json.dumps(data) if data else ""),
            "location": self.current_location,
            "state": self.state,
            "timestamp": datetime.now().isoformat()
        }
        
        # Format: Single JSON line (no parsing issues with colons/special chars)
        signal = json.dumps(signal_data)
        
        try:
            with open(signal_file, "a", encoding="utf-8") as f:
                f.write(signal + "\n")
            
            # Print for visibility (console only, no file)
            print(f"[{signal_data['timestamp']}] {self.ant_id} | {signal_type} | {data}")
            return True
        except Exception as e:
            print(f"[ERROR] {self.ant_id} | SIGNAL_ERROR | {str(e)}")
            return False
    
    def mark_territory(self):
        """Mark territory via signal only - no file markers"""
        self.send_signal("TERRITORY_CLAIMED", json.dumps({
            "location": self.current_location,
            "ant_id": self.ant_id
        }))
        return True
    
    def is_location_claimed(self, location_path):
        """Check if a location already has an ant by reading signals"""
        project_root = self.find_project_root()
        if not project_root:
            return False
        
        signal_file = os.path.join(project_root, "ant_signals.txt")
        if not os.path.exists(signal_file):
            return False
        
        try:
            # Normalize paths for comparison
            normalized_target = os.path.normpath(location_path).lower()
            
            # Read recent signals (last 1000 lines for performance)
            with open(signal_file, "r", encoding="utf-8") as f:
                lines = f.readlines()
                recent_lines = lines[-1000:] if len(lines) > 1000 else lines
            
            # Check for active ants in this location
            active_ants_in_location = set()
            dead_ants = set()
            
            for line in recent_lines:
                line = line.strip()
                if not line:
                    continue
                
                try:
                    signal_data = json.loads(line)
                    ant_id = signal_data.get("ant_id", "")
                    signal_type = signal_data.get("signal_type", "")
                    location = signal_data.get("location", "")
                    state = signal_data.get("state", "")
                    
                    # Track dead ants
                    if signal_type == "ANT_DIED":
                        dead_ants.add(ant_id)
                        if ant_id in active_ants_in_location:
                            active_ants_in_location.remove(ant_id)
                        continue
                    
                    # Check if this ant is in the target location
                    if ant_id and ant_id != self.ant_id and ant_id not in dead_ants:
                        if location:
                            normalized_location = os.path.normpath(location).lower()
                            if normalized_location == normalized_target:
                                # Found an active ant in this location
                                active_ants_in_location.add(ant_id)
                except:
                    continue
            
            # If any active ants found in this location, it's claimed
            return len(active_ants_in_location) > 0
            
        except Exception as e:
            # If we can't check, assume not claimed (safer to explore)
            return False
    
    def assess_territory(self):
        """Look at current location and see what subdirectories need coverage"""
        self.state = "ASSESSING"
        self.send_signal("ASSESSING_TERRITORY", json.dumps({"location": self.current_location}))
        
        # Delay to make assessment visible (slower for better observation)
        time.sleep(1.0)
        
        unexplored_subdirs = []
        
        try:
            items = os.listdir(self.current_location)
            for item in items:
                item_path = os.path.join(self.current_location, item)
                
                # Only look at directories
                if os.path.isdir(item_path):
                    # Check if this location already has an ant
                    if not self.is_location_claimed(item_path):
                        # Not claimed - add to unexplored subdirs
                        unexplored_subdirs.append({
                            "path": item_path,
                            "name": item
                        })
                    # If already claimed, skip it (another ant is already there)
        except Exception as e:
            self.send_signal("ASSESS_ERROR", json.dumps({"error": str(e)}))
            return []
        
        self.send_signal("TERRITORY_ASSESSED", json.dumps({
            "unexplored_areas": len(unexplored_subdirs),
            "areas": unexplored_subdirs
        }))
        
        return unexplored_subdirs
    
    def divide_territory(self, areas):
        """Split into multiple ants, each taking an area"""
        if not areas or len(areas) == 0:
            return []
        
        self.state = "DIVIDING"
        self.send_signal("DIVIDING_TERRITORY", json.dumps({
            "areas_count": len(areas),
            "areas": [a["name"] for a in areas]
        }))
        
        # Delay to make division visible (slower for better observation)
        time.sleep(1.5)
        
        child_ants = []
        
        # Create child ants for each area (except the last one - we'll take it)
        for i, area in enumerate(areas[:-1]):  # All but last
            child_ant = self.spawn_child_ant(area["path"])
            if child_ant:
                child_ants.append(child_ant)
                # Delay between spawning children (slower for better observation)
                time.sleep(0.8)
        
        # Original ant takes the last area
        if areas:
            self.assigned_area = areas[-1]["path"]
            self.current_location = areas[-1]["path"]
            try:
                os.chdir(self.assigned_area)
                self.current_location = os.getcwd()
            except:
                pass
        
        self.send_signal("TERRITORY_DIVIDED", json.dumps({
            "children_spawned": len(child_ants),
            "my_new_area": self.assigned_area
        }))
        
        return child_ants
    
    def spawn_child_ant(self, assigned_area):
        """Spawn a child ant with assigned area"""
        try:
            # Get current script path
            script_path = os.path.abspath(__file__)
            
            # Generate child ID
            timestamp = int(time.time() * 1000)
            random_part = os.getpid() % 10000 + len(assigned_area) % 1000
            child_id = f"ANT_{timestamp}_{random_part}"
            
            # Find project root for script path
            project_root = self.find_project_root()
            if project_root:
                # Check if emergent_ant.py is in ants/ or root
                ants_path = os.path.join(project_root, "ants", "emergent_ant.py")
                root_path = os.path.join(project_root, "emergent_ant.py")
                if os.path.exists(ants_path):
                    script_path = ants_path
                elif os.path.exists(root_path):
                    script_path = root_path
                else:
                    script_path = os.path.abspath(__file__)
            else:
                # Fallback to current file location
                script_path = os.path.abspath(__file__)
            
            # Spawn child process
            # Use absolute path for area
            abs_area = os.path.abspath(assigned_area)
            
            child_process = subprocess.Popen([
                sys.executable,
                script_path,
                "--ant-id", child_id,
                "--area", abs_area,
                "--parent", self.ant_id
            ], cwd=os.path.dirname(abs_area) if os.path.isdir(abs_area) else os.path.dirname(abs_area))
            
            self.send_signal("CHILD_SPAWNED", json.dumps({
                "child_id": child_id,
                "assigned_area": assigned_area,
                "process_id": child_process.pid
            }))
            
            return {
                "ant_id": child_id,
                "area": assigned_area,
                "process": child_process
            }
            
        except Exception as e:
            self.send_signal("SPAWN_ERROR", json.dumps({"error": str(e)}))
            return None
    
    def check_for_work(self):
        """Check if there are files to process in current location"""
        self.state = "CHECKING_WORK"
        
        try:
            items = os.listdir(self.current_location)
            files = [item for item in items if os.path.isfile(os.path.join(self.current_location, item))]
            
            # Filter out any system/temp files (but work with any real files)
            work_files = [f for f in files if not f.startswith(".") and not f.endswith(".tmp")]
            
            self.send_signal("WORK_CHECKED", json.dumps({
                "files_found": len(work_files),
                "files": work_files,
                "is_empty": len(work_files) == 0
            }))
            
            # Delay to make checking visible
            time.sleep(0.8)
            
            return work_files
            
        except Exception as e:
            self.send_signal("WORK_CHECK_ERROR", json.dumps({"error": str(e)}))
            return []
    
    def process_work(self, files):
        """Process files in current location - works with ANY filename!"""
        self.state = "WORKING"
        
        # Send explicit WORKING state signal so visualizer can see it
        self.send_signal("WORKING", json.dumps({
            "files_to_process": len(files),
            "files": files,
            "location": self.current_location
        }))
        
        signals_sent_count = 0
        
        for file in files:
            file_path = os.path.join(self.current_location, file)
            try:
                size = os.path.getsize(file_path)
                
                self.send_signal("FILE_PROCESSED", json.dumps({
                    "file": file,  # Any filename works!
                    "size": size,
                    "path": file_path
                }))
                
                # Send signal for all files (not just pass.txt)
                # This shows ants work with any filename
                if file.lower() == "pass.txt":
                    if self.send_signal("TARGET_FOUND", file_path):
                        signals_sent_count += 1
                else:
                    if self.send_signal("FILE_PROCESSED", file_path):
                        signals_sent_count += 1
                
                # Add delay to make actions visible in visualizer (slower for better observation)
                time.sleep(1.5)  # 1.5 second delay per file
                
            except Exception as e:
                self.send_signal("FILE_PROCESS_ERROR", json.dumps({"error": str(e), "file": file}))
        
        self.send_signal("WORK_COMPLETE", json.dumps({
            "files_processed": len(files),
            "signals_sent": signals_sent_count,
            "is_met_conditions": True
        }))
    
    def find_project_root(self):
        """Find project root directory"""
        # Try current location first
        current = self.current_location
        max_levels = 15
        levels = 0
        
        while current and levels < max_levels:
            # Check for core.py in core/ or root, or emergent_ant.py in ants/ or root
            if (os.path.exists(os.path.join(current, "core.py")) or 
                os.path.exists(os.path.join(current, "core", "core.py")) or
                os.path.exists(os.path.join(current, "emergent_ant.py")) or
                os.path.exists(os.path.join(current, "ants", "emergent_ant.py"))):
                return current
            parent = os.path.dirname(current)
            if parent == current:
                break
            current = parent
            levels += 1
        
        # Try from script location (ants/ directory)
        script_dir = os.path.dirname(os.path.abspath(__file__))
        # Go up one level from ants/ to get project root
        project_root = os.path.dirname(script_dir)
        if os.path.exists(os.path.join(project_root, "core")) or os.path.exists(os.path.join(project_root, "ants")):
            return project_root
        
        return None
    
    def self_destruct(self, reason="mission_complete"):
        """Clean up and terminate - NO FILES TO CLEAN UP (signal-only system)"""
        self.state = "DYING"
        self.send_signal("SELF_DESTRUCT", json.dumps({"reason": reason}))
        
        # No files to clean up - signal-only system!
        
        self.alive = False
        self.send_signal("ANT_DIED", json.dumps({"reason": reason}))
    
    def run(self):
        """Main ant lifecycle - continues until no more work or territory to divide"""
        # Mark territory (via signal)
        self.mark_territory()
        time.sleep(0.5)  # Delay after marking territory
        
        # Keep processing until done
        max_iterations = 100  # Safety limit (increased to handle deep folder structures)
        iteration = 0
        work_completed = False
        signals_sent = False
        
        while self.alive and iteration < max_iterations:
            iteration += 1
            
            # Log if we're getting close to the limit (for debugging)
            if iteration >= max_iterations - 5:
                self.send_signal("ITERATION_WARNING", json.dumps({
                    "iteration": iteration,
                    "max_iterations": max_iterations,
                    "location": self.current_location
                }))
            
            # Assess territory - are there subdirectories to cover?
            subdirs = self.assess_territory()
            
            # Check for files in current location FIRST (even if there are subdirs)
            # This ensures files get processed before the ant moves on
            files = self.check_for_work()
            
            if len(files) > 0:
                # Found files! Process them FIRST before dividing
                self.process_work(files)
                work_completed = True
                signals_sent = True  # process_work sends signals
            
            # Now handle subdirectories
            if len(subdirs) > 0:
                # Divide territory and spawn child ants for subdirectories
                self.divide_territory(subdirs)
                # After dividing, we take the last area
                # Continue loop to assess the new area and its subdirs
                time.sleep(0.5)  # Delay after dividing territory
                continue  # Go back to start of loop to assess new area
            
            # No subdirectories - check if we're done
            if len(files) > 0:
                # We processed files and there are no more subdirs - DIE
                self.send_signal("MISSION_COMPLETE", json.dumps({
                    "reason": "work_processed_signals_sent_no_more_subdirs",
                    "files_processed": len(files),
                    "signals_sent": True,
                    "is_met_conditions": True,
                    "no_more_subdirs": True,
                    "idle": True
                }))
                self.self_destruct("work_complete")
                break
            else:
                # No files and no subdirs - empty folder, die
                self.send_signal("NO_WORK", json.dumps({"reason": "empty_folder"}))
                self.self_destruct("empty_folder")
                break
            
            # Safety check: If work was completed and signals sent, and no more subdirs, die
            if work_completed and signals_sent:
                subdirs_check = self.assess_territory()
                if len(subdirs_check) == 0:
                    # Work done, signals sent, IS MET conditions met, idle - DIE
                    self.send_signal("MISSION_COMPLETE", json.dumps({
                        "reason": "idle_after_work_complete",
                        "work_completed": True,
                        "signals_sent": True,
                        "is_met_conditions": True,
                        "idle": True,
                        "no_more_work": True
                    }))
                    self.self_destruct("idle_after_completion")
                    break
        
        # If we exit the loop due to max_iterations, self-destruct
        if iteration >= max_iterations and self.alive:
            self.send_signal("ITERATION_LIMIT_REACHED", json.dumps({
                "iteration": iteration,
                "max_iterations": max_iterations,
                "location": self.current_location,
                "reason": "Hit max_iterations limit before completing mission"
            }))
            self.self_destruct("iteration_limit_reached")

def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser()
    parser.add_argument("--ant-id", help="Ant ID")
    parser.add_argument("--area", help="Assigned area")
    parser.add_argument("--parent", help="Parent ant ID")
    args = parser.parse_args()
    
    # Create ant
    ant = EmergentAnt(
        ant_id=args.ant_id,
        assigned_area=args.area,
        parent_id=args.parent
    )
    
    # Run ant
    ant.run()

if __name__ == "__main__":
    main()
