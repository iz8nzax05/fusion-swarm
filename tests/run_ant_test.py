"""
Test Runner for Ant Actions
Runs the test ant and shows detailed logs of what it does.
"""
import os
import sys
import subprocess
import time
import json
from datetime import datetime

def print_section(title):
    """Print a formatted section header"""
    print("\n" + "="*70)
    print(f"  {title}")
    print("="*70 + "\n")

def print_action(action_type, details):
    """Print a formatted action"""
    timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
    print(f"[{timestamp}] {action_type:20} | {details}")

def run_ant_test(test_location=None):
    """Run the test ant and monitor its actions"""
    
    if not test_location:
        # Use test_environment if it exists, otherwise current directory
        if os.path.exists("test_environment"):
            test_location = "test_environment"
        else:
            test_location = "."
    
    print_section("ANT ACTION TEST RUNNER")
    print(f"Test Location: {os.path.abspath(test_location)}")
    print(f"Start Time: {datetime.now().isoformat()}")
    
    # Make sure test_ant_with_actions.py exists (now in tests/ directory)
    test_ant_script = os.path.join("tests", "test_ant_with_actions.py")
    if not os.path.exists(test_ant_script):
        # Try absolute path
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        test_ant_script = os.path.join(project_root, "tests", "test_ant_with_actions.py")
        if not os.path.exists(test_ant_script):
            print(f"ERROR: test_ant_with_actions.py not found in tests/ directory!")
            return False
    
    # Copy test ant to test location
    print_action("SETUP", f"Copying test ant to {test_location}")
    test_ant_in_location = os.path.join(test_location, "test_ant_with_actions.py")
    
    try:
        import shutil
        # Use absolute path for source
        if not os.path.isabs(test_ant_script):
            project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            test_ant_script = os.path.join(project_root, test_ant_script)
        shutil.copy2(test_ant_script, test_ant_in_location)
        print_action("SETUP", f"Test ant copied to {test_ant_in_location}")
    except Exception as e:
        print_action("SETUP_ERROR", str(e))
        return False
    
    # Run the ant
    print_section("RUNNING ANT")
    print(f"Executing: python {test_ant_in_location}")
    print(f"Working Directory: {os.path.abspath(test_location)}\n")
    
    try:
        process = subprocess.Popen(
            [sys.executable, "test_ant_with_actions.py"],
            cwd=test_location,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1
        )
        
        # Monitor output in real-time
        print("--- ANT OUTPUT ---")
        stdout_lines = []
        stderr_lines = []
        
        # Read stdout
        for line in process.stdout:
            line = line.strip()
            if line:
                print(line)
                stdout_lines.append(line)
        
        # Read stderr
        for line in process.stderr:
            line = line.strip()
            if line:
                print(f"STDERR: {line}")
                stderr_lines.append(line)
        
        # Wait for completion
        return_code = process.wait()
        
        print(f"\n--- ANT EXITED WITH CODE: {return_code} ---\n")
        
    except Exception as e:
        print_action("EXECUTION_ERROR", str(e))
        return False
    
    # Wait a bit for spawned ants to create logs
    if return_code == 0:
        print_action("WAITING", "Waiting for spawned ants to create logs...")
        time.sleep(3)  # Give spawned ants time to run
    
    # Analyze results
    print_section("ANALYZING RESULTS")
    
    # Check for log files (recursively in case spawned ants are in subdirs)
    log_files = []
    for root, dirs, files in os.walk(test_location):
        for item in files:
            if item.endswith("_actions.log"):
                log_files.append(os.path.join(root, item))
    
    if log_files:
        print(f"Found {len(log_files)} action log file(s):")
        
        # Group by ant ID
        ant_logs = {}
        for log_file in log_files:
            # Extract ant ID from filename
            filename = os.path.basename(log_file)
            ant_id = filename.replace("_actions.log", "")
            if ant_id not in ant_logs:
                ant_logs[ant_id] = []
            ant_logs[ant_id].append(log_file)
        
        for ant_id, files in sorted(ant_logs.items()):
            print(f"\n  Ant: {ant_id}")
            for log_file in files:
                print(f"    Log: {log_file}")
                
                # Read and summarize log
                try:
                    with open(log_file, "r", encoding="utf-8") as f:
                        log_entries = []
                        for line in f:
                            if line.strip():
                                try:
                                    entry = json.loads(line.strip())
                                    log_entries.append(entry)
                                except:
                                    pass
                        
                        print(f"      Total actions: {len(log_entries)}")
                        
                        # Check if this is a spawned ant
                        is_spawned = False
                        parent_ant = None
                        for entry in log_entries:
                            if entry.get("action") == "SPAWN_INFO":
                                is_spawned = True
                                parent_ant = entry.get("details", {}).get("parent_ant")
                                break
                        
                        if is_spawned and parent_ant:
                            print(f"      👶 Spawned by: {parent_ant}")
                        
                        # Count action types
                        action_counts = {}
                        for entry in log_entries:
                            action_type = entry.get("action", "UNKNOWN")
                            action_counts[action_type] = action_counts.get(action_type, 0) + 1
                        
                        print("      Action breakdown:")
                        for action_type, count in sorted(action_counts.items()):
                            print(f"        {action_type}: {count}")
                except Exception as e:
                    print(f"      Error reading log: {e}")
    else:
        print("No action log files found")
    
    # Check for marker files
    marker_files = []
    for item in os.listdir(test_location):
        if item.endswith("_marker.txt"):
            marker_files.append(os.path.join(test_location, item))
    
    if marker_files:
        print(f"\nFound {len(marker_files)} marker file(s):")
        for marker_file in marker_files:
            print(f"  - {marker_file}")
            try:
                with open(marker_file, "r", encoding="utf-8") as f:
                    marker_data = json.load(f)
                    print(f"    Ant ID: {marker_data.get('ant_id')}")
                    print(f"    Actions: {marker_data.get('actions_performed')}")
            except:
                pass
    
    # Check for created files
    created_files = []
    for item in os.listdir(test_location):
        if item.endswith("_test_output.txt") or (item.startswith("ANT_") and item.endswith(".py")):
            created_files.append(os.path.join(test_location, item))
    
    if created_files:
        print(f"\nFound {len(created_files)} created file(s):")
        for created_file in created_files:
            print(f"  - {created_file}")
    
    # Check for signals
    signal_file = "ant_signals.txt"
    if os.path.exists(signal_file):
        print(f"\nSignal file found: {signal_file}")
        try:
            with open(signal_file, "r", encoding="utf-8") as f:
                signals = f.readlines()
                print(f"  Total signals: {len(signals)}")
                print("  Recent signals:")
                for signal in signals[-5:]:  # Last 5 signals
                    print(f"    {signal.strip()}")
        except Exception as e:
            print(f"  Error reading signals: {e}")
    else:
        print(f"\nNo signal file found at {signal_file}")
    
    # Summary
    print_section("TEST SUMMARY")
    print(f"Return Code: {return_code}")
    print(f"Log Files: {len(log_files)}")
    print(f"Marker Files: {len(marker_files)}")
    print(f"Created Files: {len(created_files)}")
    print(f"Signals Sent: {'Yes' if os.path.exists(signal_file) else 'No'}")
    
    if return_code == 0:
        print("\n✅ TEST PASSED - Ant executed successfully!")
    else:
        print("\n❌ TEST FAILED - Ant exited with error code")
    
    return return_code == 0

if __name__ == "__main__":
    # Determine test location
    test_location = None
    if len(sys.argv) > 1:
        test_location = sys.argv[1]
    
    success = run_ant_test(test_location)
    sys.exit(0 if success else 1)

