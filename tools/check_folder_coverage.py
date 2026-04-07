"""
Check Folder Coverage
Verifies that all folders in test_environment were visited by at least one ant
"""
import os
import json
import sys

def find_project_root():
    """Find project root directory"""
    current = os.path.dirname(os.path.abspath(__file__))
    max_levels = 10
    levels = 0
    
    while current and levels < max_levels:
        if (os.path.exists(os.path.join(current, "core")) or 
            os.path.exists(os.path.join(current, "ants"))):
            return current
        parent = os.path.dirname(current)
        if parent == current:
            break
        current = parent
        levels += 1
    
    # Fallback: go up one level from tools/
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(script_dir)
    return project_root

def get_all_folders(base_path):
    """Get all folder paths in the test environment"""
    all_folders = set()
    
    if not os.path.exists(base_path):
        return all_folders
    
    # Normalize base path
    base_path_normalized = os.path.normpath(os.path.abspath(base_path))
    all_folders.add(base_path_normalized.lower())
    
    # Walk through all directories
    for root, dirs, files in os.walk(base_path):
        root_normalized = os.path.normpath(os.path.abspath(root))
        all_folders.add(root_normalized.lower())
    
    return all_folders

def get_visited_folders(signal_file):
    """Get all folders that were visited by ants from signal file"""
    visited_folders = set()
    ant_visits = {}  # ant_id -> set of folders visited
    
    if not os.path.exists(signal_file):
        return visited_folders, ant_visits
    
    try:
        with open(signal_file, "r", encoding="utf-8") as f:
            lines = f.readlines()
        
        # Process last 2000 lines (recent activity)
        lines_to_process = lines[-2000:] if len(lines) > 2000 else lines
        
        for line in lines_to_process:
            line = line.strip()
            if not line:
                continue
            
            try:
                # Parse JSON signal
                signal_data = json.loads(line)
                ant_id = signal_data.get("ant_id", "")
                signal_type = signal_data.get("signal_type", "")
                location = signal_data.get("location", "")
                
                # Skip dead ants
                if signal_type == "ANT_DIED":
                    continue
                
                if ant_id and location:
                    location_normalized = os.path.normpath(os.path.abspath(location)).lower()
                    visited_folders.add(location_normalized)
                    
                    # Track per-ant visits
                    if ant_id not in ant_visits:
                        ant_visits[ant_id] = set()
                    ant_visits[ant_id].add(location_normalized)
                    
            except json.JSONDecodeError:
                # Try old format
                try:
                    parts = line.split(":", 4)
                    if len(parts) >= 4:
                        ant_id = parts[0]
                        signal_type = parts[1]
                        location = parts[3]
                        
                        if signal_type != "ANT_DIED" and ant_id and location:
                            location_normalized = os.path.normpath(os.path.abspath(location)).lower()
                            visited_folders.add(location_normalized)
                            
                            if ant_id not in ant_visits:
                                ant_visits[ant_id] = set()
                            ant_visits[ant_id].add(location_normalized)
                except:
                    continue
            except:
                continue
                
    except Exception as e:
        print(f"Error reading signal file: {e}")
    
    return visited_folders, ant_visits

def check_coverage():
    """Check if all folders were visited by at least one ant"""
    print("="*70)
    print("FOLDER COVERAGE CHECK")
    print("="*70)
    
    # Find project root
    project_root = find_project_root()
    if not project_root:
        print("ERROR: Could not find project root!")
        return
    
    test_env_path = os.path.join(project_root, "test_environment")
    signal_file = os.path.join(project_root, "ant_signals.txt")
    
    print(f"\nProject root: {project_root}")
    print(f"Test environment: {test_env_path}")
    print(f"Signal file: {signal_file}")
    
    # Get all folders in test environment
    print("\n[1/3] Scanning test environment folders...")
    all_folders = get_all_folders(test_env_path)
    print(f"  ✅ Found {len(all_folders)} folders total")
    
    if len(all_folders) == 0:
        print("  ⚠️  No folders found in test_environment!")
        return
    
    # Get visited folders from signals
    print("\n[2/3] Analyzing ant signals...")
    visited_folders, ant_visits = get_visited_folders(signal_file)
    print(f"  ✅ Found {len(visited_folders)} visited folders")
    print(f"  ✅ Found {len(ant_visits)} unique ants")
    
    # Compare
    print("\n[3/3] Comparing coverage...")
    unvisited_folders = all_folders - visited_folders
    coverage_percent = (len(visited_folders) / len(all_folders) * 100) if all_folders else 0
    
    # Results
    print("\n" + "="*70)
    print("COVERAGE RESULTS")
    print("="*70)
    print(f"Total folders: {len(all_folders)}")
    print(f"Visited folders: {len(visited_folders)}")
    print(f"Unvisited folders: {len(unvisited_folders)}")
    print(f"Coverage: {coverage_percent:.1f}%")
    
    if len(unvisited_folders) == 0:
        print("\n✅ SUCCESS: All folders were visited by at least one ant!")
    else:
        print(f"\n⚠️  WARNING: {len(unvisited_folders)} folders were NOT visited:")
        for folder in sorted(unvisited_folders):
            print(f"  - {folder}")
    
    # Show ant distribution
    print("\n" + "="*70)
    print("ANT DISTRIBUTION")
    print("="*70)
    if ant_visits:
        print(f"Total unique ants: {len(ant_visits)}")
        visits_per_ant = [len(folders) for folders in ant_visits.values()]
        if visits_per_ant:
            print(f"Average folders per ant: {sum(visits_per_ant) / len(visits_per_ant):.1f}")
            print(f"Most folders visited by one ant: {max(visits_per_ant)}")
            print(f"Least folders visited by one ant: {min(visits_per_ant)}")
        
        # Show top ants
        sorted_ants = sorted(ant_visits.items(), key=lambda x: len(x[1]), reverse=True)
        print(f"\nTop 5 ants by folder coverage:")
        for i, (ant_id, folders) in enumerate(sorted_ants[:5], 1):
            print(f"  {i}. {ant_id}: {len(folders)} folders")
    else:
        print("No ant visits found in signals")
    
    print("\n" + "="*70)

if __name__ == "__main__":
    check_coverage()

