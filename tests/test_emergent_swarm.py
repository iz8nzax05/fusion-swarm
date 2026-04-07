"""
Test Emergent Swarm - Start with 1 ant, watch it divide into many
"""
import os
import sys
import time
import subprocess
import json
from datetime import datetime
from collections import defaultdict

def count_ants_in_logs(base_path="test_environment"):
    """Count how many ants have logged actions"""
    ant_ids = set()
    
    if not os.path.exists(base_path):
        return 0
    
    for root, dirs, files in os.walk(base_path):
        for file in files:
            if file.endswith("_log.jsonl"):
                ant_id = file.replace("_log.jsonl", "")
                ant_ids.add(ant_id)
    
    return len(ant_ids)

def count_territory_markers(base_path="test_environment"):
    """Count territory markers (active ants)"""
    markers = []
    
    if not os.path.exists(base_path):
        return []
    
    for root, dirs, files in os.walk(base_path):
        for file in files:
            if file.endswith("_territory.txt"):
                markers.append(os.path.join(root, file))
    
    return markers

def get_ant_summary(base_path="test_environment"):
    """Get summary of all ants"""
    ant_data = defaultdict(lambda: {
        "actions": [],
        "location": None,
        "parent": None,
        "state": "unknown"
    })
    
    if not os.path.exists(base_path):
        return ant_data
    
    # Read all log files
    for root, dirs, files in os.walk(base_path):
        for file in files:
            if file.endswith("_log.jsonl"):
                ant_id = file.replace("_log.jsonl", "")
                log_file = os.path.join(root, file)
                
                try:
                    with open(log_file, "r", encoding="utf-8") as f:
                        for line in f:
                            if line.strip():
                                try:
                                    entry = json.loads(line.strip())
                                    ant_data[ant_id]["actions"].append(entry)
                                    ant_data[ant_id]["location"] = entry.get("location", root)
                                    ant_data[ant_id]["state"] = entry.get("state", "unknown")
                                    
                                    if entry.get("action") == "SPAWNED":
                                        parent = entry.get("details", {}).get("parent_id")
                                        if parent:
                                            ant_data[ant_id]["parent"] = parent
                                except:
                                    pass
                except:
                    pass
    
    return ant_data

def print_summary(ant_data, markers):
    """Print summary of swarm"""
    print("\n" + "="*70)
    print("SWARM SUMMARY")
    print("="*70)
    print(f"Total Ants: {len(ant_data)}")
    print(f"Active Territories: {len(markers)}")
    
    # Count by state
    states = defaultdict(int)
    for ant_id, data in ant_data.items():
        states[data["state"]] += 1
    
    print(f"\nAnts by State:")
    for state, count in sorted(states.items()):
        print(f"  {state}: {count}")
    
    # Show parent-child relationships
    print(f"\nAnt Hierarchy:")
    root_ants = [aid for aid, data in ant_data.items() if data["parent"] is None]
    print(f"  Root ants: {len(root_ants)}")
    
    children = defaultdict(list)
    for ant_id, data in ant_data.items():
        if data["parent"]:
            children[data["parent"]].append(ant_id)
    
    print(f"  Total children spawned: {sum(len(v) for v in children.values())}")
    
    # Show locations
    print(f"\nAnts by Location:")
    locations = defaultdict(list)
    for ant_id, data in ant_data.items():
        if data["location"]:
            locations[data["location"]].append(ant_id)
    
    for location, ants in sorted(locations.items()):
        print(f"  {location}: {len(ants)} ant(s)")

def run_emergent_swarm_test():
    """Run the emergent swarm test"""
    print("="*70)
    print("EMERGENT SWARM TEST")
    print("="*70)
    print("Starting with 1 ant, watching it divide into many...")
    print()
    
    # Make sure test environment exists
    test_env = "test_environment"
    if not os.path.exists(test_env):
        print(f"ERROR: {test_env} not found!")
        print("Run: python fresh_test_setup.py first")
        return False
    
    # Get the emergent ant script (now in ants/ directory)
    ant_script = os.path.join("ants", "emergent_ant.py")
    if not os.path.exists(ant_script):
        # Try absolute path
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        ant_script = os.path.join(project_root, "ants", "emergent_ant.py")
        if not os.path.exists(ant_script):
            print(f"ERROR: emergent_ant.py not found in ants/ directory!")
            return False
    
    # Start the first ant in the root
    print(f"[{datetime.now().strftime('%H:%M:%S')}] Starting root ant...")
    
    # Use absolute path for script
    if not os.path.isabs(ant_script):
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        script_path = os.path.join(project_root, ant_script)
    else:
        script_path = ant_script
    
    area_path = os.path.abspath(test_env)
    
    root_ant_process = subprocess.Popen([
        sys.executable,
        script_path,
        "--area", area_path
    ], cwd=os.path.dirname(script_path))
    
    print(f"Root ant started (PID: {root_ant_process.pid})")
    print("\nWatching swarm develop...")
    print("(This may take a moment as ants divide and process...)\n")
    
    # Monitor for up to 60 seconds
    start_time = time.time()
    max_time = 60
    check_interval = 2
    
    last_count = 0
    
    while time.time() - start_time < max_time:
        time.sleep(check_interval)
        
        # Count ants
        ant_count = count_ants_in_logs(test_env)
        markers = count_territory_markers(test_env)
        
        if ant_count != last_count:
            elapsed = int(time.time() - start_time)
            print(f"[{elapsed:3d}s] Ants: {ant_count} | Active territories: {len(markers)}")
            last_count = ant_count
        
        # Check if root ant is done
        if root_ant_process.poll() is not None:
            # Root ant finished, wait a bit for children
            time.sleep(5)
            break
    
    # Final summary
    print("\n" + "="*70)
    print("FINAL RESULTS")
    print("="*70)
    
    ant_data = get_ant_summary(test_env)
    markers = count_territory_markers(test_env)
    
    print_summary(ant_data, markers)
    
    # Show some example ants
    print(f"\nExample Ants (first 10):")
    for i, (ant_id, data) in enumerate(list(ant_data.items())[:10]):
        print(f"  {ant_id}:")
        print(f"    Location: {data['location']}")
        print(f"    State: {data['state']}")
        print(f"    Actions: {len(data['actions'])}")
        if data['parent']:
            print(f"    Parent: {data['parent']}")
    
    # Check signals
    signal_file = "ant_signals.txt"
    if os.path.exists(signal_file):
        with open(signal_file, "r") as f:
            signals = f.readlines()
        print(f"\nSignals sent: {len(signals)}")
        if signals:
            print("Recent signals:")
            for signal in signals[-5:]:
                print(f"  {signal.strip()}")
    
    print("\n" + "="*70)
    print("TEST COMPLETE")
    print("="*70)
    
    return True

if __name__ == "__main__":
    run_emergent_swarm_test()

