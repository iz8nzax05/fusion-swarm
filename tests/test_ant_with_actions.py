"""
Test Ant with Actions and Logging
This ant performs actual work and logs everything it does.
"""
import os
import time
import json
import shutil
from datetime import datetime

class ActionLogger:
    """Logs all ant actions to a file"""
    def __init__(self, ant_id, log_dir="."):
        self.ant_id = ant_id
        self.log_file = os.path.join(log_dir, f"{ant_id}_actions.log")
        self.actions = []
        
    def log(self, action_type, details, result="success"):
        """Log an action"""
        entry = {
            "timestamp": datetime.now().isoformat(),
            "ant_id": self.ant_id,
            "action": action_type,
            "details": details,
            "result": result
        }
        self.actions.append(entry)
        
        # Write to file immediately
        with open(self.log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")
        
        # Also print for visibility
        print(f"[{entry['timestamp']}] {self.ant_id} | {action_type} | {details} | {result}")

class TestAnt:
    def __init__(self, ant_id="TEST_ANT_001"):
        self.ant_id = ant_id
        self.current_location = os.getcwd()
        self.logger = ActionLogger(ant_id, self.current_location)
        self.actions_performed = 0
        
        self.logger.log("SPAWNED", {"location": self.current_location})
        print(f"\n{'='*60}")
        print(f"ANT {ant_id} STARTED")
        print(f"Location: {self.current_location}")
        print(f"{'='*60}\n")
    
    def action_scan_files(self):
        """Action: Scan directory for files"""
        self.logger.log("SCAN_START", {"location": self.current_location})
        
        files_found = []
        try:
            items = os.listdir(self.current_location)
            for item in items:
                item_path = os.path.join(self.current_location, item)
                if os.path.isfile(item_path):
                    size = os.path.getsize(item_path)
                    files_found.append({
                        "name": item,
                        "size": size,
                        "path": item_path
                    })
                    self.logger.log("FILE_FOUND", {
                        "file": item,
                        "size": size
                    })
        except Exception as e:
            self.logger.log("SCAN_ERROR", {"error": str(e)}, "error")
            return False
        
        self.logger.log("SCAN_COMPLETE", {
            "files_count": len(files_found),
            "files": files_found
        })
        self.actions_performed += 1
        return files_found
    
    def action_create_marker(self):
        """Action: Create a marker file showing ant was here"""
        marker_file = os.path.join(self.current_location, f"{self.ant_id}_marker.txt")
        try:
            marker_data = {
                "ant_id": self.ant_id,
                "timestamp": time.time(),
                "location": self.current_location,
                "actions_performed": self.actions_performed
            }
            with open(marker_file, "w", encoding="utf-8") as f:
                json.dump(marker_data, f, indent=2)
            
            self.logger.log("MARKER_CREATED", {
                "marker_file": marker_file,
                "data": marker_data
            })
            self.actions_performed += 1
            return True
        except Exception as e:
            self.logger.log("MARKER_ERROR", {"error": str(e)}, "error")
            return False
    
    def action_find_target_file(self, target_name="pass.txt"):
        """Action: Search for target file"""
        self.logger.log("TARGET_SEARCH_START", {"target": target_name})
        
        found_paths = []
        try:
            for root, dirs, files in os.walk(self.current_location):
                for file in files:
                    if file.lower() == target_name.lower():
                        full_path = os.path.join(root, file)
                        found_paths.append(full_path)
                        self.logger.log("TARGET_FOUND", {
                            "file": file,
                            "path": full_path
                        }, "success")
        except Exception as e:
            self.logger.log("TARGET_SEARCH_ERROR", {"error": str(e)}, "error")
            return []
        
        self.logger.log("TARGET_SEARCH_COMPLETE", {
            "found_count": len(found_paths),
            "paths": found_paths
        })
        self.actions_performed += 1
        return found_paths
    
    def action_send_signal(self, signal_type, data=""):
        """Action: Send signal to core"""
        # Find project root
        project_root = self.find_project_root()
        if not project_root:
            self.logger.log("SIGNAL_ERROR", {
                "error": "Could not find project root"
            }, "error")
            return False
        
        signal_file = os.path.join(project_root, "ant_signals.txt")
        signal = f"{self.ant_id}:{signal_type}:{data}:{self.current_location}"
        
        try:
            with open(signal_file, "a", encoding="utf-8") as f:
                f.write(signal + "\n")
            
            self.logger.log("SIGNAL_SENT", {
                "signal": signal,
                "signal_file": signal_file
            })
            self.actions_performed += 1
            return True
        except Exception as e:
            self.logger.log("SIGNAL_ERROR", {
                "error": str(e),
                "signal": signal
            }, "error")
            return False
    
    def action_create_file(self, filename, content="Test file created by ant"):
        """Action: Create a test file"""
        file_path = os.path.join(self.current_location, filename)
        try:
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(content)
            
            self.logger.log("FILE_CREATED", {
                "file": filename,
                "path": file_path,
                "size": len(content)
            })
            self.actions_performed += 1
            return True
        except Exception as e:
            self.logger.log("FILE_CREATE_ERROR", {
                "error": str(e),
                "file": filename
            }, "error")
            return False
    
    def action_copy_self(self, new_id=None, target_location=None, auto_run=False):
        """Action: Copy this ant script to create a new ant with different ID
        
        Args:
            new_id: ID for the new ant (auto-generated if None)
            target_location: Where to create the new ant (current location if None)
            auto_run: If True, automatically run the new ant after creating it
        """
        if not new_id:
            timestamp = int(time.time())
            new_id = f"ANT_{timestamp}_{self.actions_performed}"
        
        if not target_location:
            target_location = self.current_location
        
        try:
            # Get current script path
            current_script = __file__
            if not os.path.exists(current_script):
                # If running as generated script, use __file__
                current_script = os.path.abspath(__file__)
            
            # Read current script
            with open(current_script, "r", encoding="utf-8") as f:
                script_content = f.read()
            
            # Replace ant ID in script
            # Simple replacement - replace the ant_id in the class instantiation
            new_script_content = script_content.replace(
                f'ant_id="{self.ant_id}"',
                f'ant_id="{new_id}"'
            ).replace(
                f"ant_id='{self.ant_id}'",
                f"ant_id='{new_id}'"
            )
            
            # Write new ant file
            new_ant_file = os.path.join(target_location, f"{new_id}.py")
            with open(new_ant_file, "w", encoding="utf-8") as f:
                f.write(new_script_content)
            
            self.logger.log("ANT_COPIED", {
                "new_ant_id": new_id,
                "new_file": new_ant_file,
                "source": current_script,
                "auto_run": auto_run
            })
            
            # Optionally run the new ant
            if auto_run:
                self.logger.log("SPAWNING_NEW_ANT", {
                    "new_ant_id": new_id,
                    "new_file": new_ant_file
                })
                
                try:
                    import subprocess
                    import sys
                    
                    # Run the new ant in background
                    process = subprocess.Popen(
                        [sys.executable, f"{new_id}.py"],
                        cwd=target_location,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                        text=True
                    )
                    
                    self.logger.log("NEW_ANT_SPAWNED", {
                        "new_ant_id": new_id,
                        "process_id": process.pid,
                        "status": "running"
                    })
                    
                    # Store process info for later checking
                    self.logger.log("SPAWN_INFO", {
                        "parent_ant": self.ant_id,
                        "child_ant": new_id,
                        "child_file": new_ant_file,
                        "process_pid": process.pid
                    })
                    
                except Exception as e:
                    self.logger.log("SPAWN_ERROR", {
                        "error": str(e),
                        "new_ant_id": new_id
                    }, "error")
            
            self.actions_performed += 1
            return new_ant_file
        except Exception as e:
            self.logger.log("COPY_ERROR", {
                "error": str(e),
                "new_id": new_id
            }, "error")
            return None
    
    def action_count_files(self):
        """Action: Count files in directory"""
        try:
            count = 0
            total_size = 0
            for item in os.listdir(self.current_location):
                item_path = os.path.join(self.current_location, item)
                if os.path.isfile(item_path):
                    count += 1
                    total_size += os.path.getsize(item_path)
            
            self.logger.log("FILE_COUNT", {
                "file_count": count,
                "total_size": total_size,
                "location": self.current_location
            })
            self.actions_performed += 1
            return {"count": count, "total_size": total_size}
        except Exception as e:
            self.logger.log("COUNT_ERROR", {"error": str(e)}, "error")
            return None
    
    def find_project_root(self):
        """Find project root directory"""
        current = self.current_location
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
    
    def run_test_sequence(self):
        """Run a sequence of test actions"""
        print(f"\n{'='*60}")
        print(f"ANT {self.ant_id} - RUNNING TEST SEQUENCE")
        print(f"{'='*60}\n")
        
        # Action 1: Scan files
        print(">>> Action 1: Scanning files...")
        files = self.action_scan_files()
        time.sleep(0.5)
        
        # Action 2: Create marker
        print(">>> Action 2: Creating marker...")
        self.action_create_marker()
        time.sleep(0.5)
        
        # Action 3: Count files
        print(">>> Action 3: Counting files...")
        count_result = self.action_count_files()
        time.sleep(0.5)
        
        # Action 4: Search for target file
        print(">>> Action 4: Searching for target file...")
        targets = self.action_find_target_file("pass.txt")
        time.sleep(0.5)
        
        # Action 5: Create a test file
        print(">>> Action 5: Creating test file...")
        self.action_create_file(f"{self.ant_id}_test_output.txt", 
                               f"Created by {self.ant_id} at {time.time()}")
        time.sleep(0.5)
        
        # Action 6: Send signal
        if targets:
            print(">>> Action 6: Sending signal (target found)...")
            self.action_send_signal("REQUEST_MODULE", "002")
        else:
            print(">>> Action 6: Sending signal (no target)...")
            self.action_send_signal("ANT_SPAWNED", self.current_location)
        time.sleep(0.5)
        
        # Action 7: Copy self (reproduction test)
        print(">>> Action 7: Copying self (reproduction test)...")
        new_ant_file = self.action_copy_self(auto_run=True)  # Auto-run the new ant!
        time.sleep(2)  # Give new ant time to start and log
        
        # Summary
        print(f"\n{'='*60}")
        print(f"ANT {self.ant_id} - TEST SEQUENCE COMPLETE")
        print(f"{'='*60}")
        print(f"Actions performed: {self.actions_performed}")
        print(f"Files found: {len(files) if files else 0}")
        print(f"Target files found: {len(targets)}")
        print(f"Log file: {self.logger.log_file}")
        if new_ant_file:
            print(f"New ant created: {new_ant_file}")
        print(f"{'='*60}\n")
        
        return {
            "actions_performed": self.actions_performed,
            "files_found": len(files) if files else 0,
            "targets_found": len(targets),
            "log_file": self.logger.log_file,
            "new_ant_file": new_ant_file
        }

if __name__ == "__main__":
    # Create and run test ant
    ant = TestAnt("TEST_ANT_001")
    results = ant.run_test_sequence()
    
    print("\n" + "="*60)
    print("TEST RESULTS SUMMARY")
    print("="*60)
    print(json.dumps(results, indent=2))
    print("="*60)

