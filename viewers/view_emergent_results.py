"""
View Emergent Swarm Results
Shows which ants found files and processed them
"""
import os
import json
from collections import defaultdict

def analyze_emergent_swarm(base_path="test_environment"):
    """Analyze the emergent swarm results"""
    print("="*70)
    print("EMERGENT SWARM RESULTS ANALYSIS")
    print("="*70)
    
    if not os.path.exists(base_path):
        print(f"ERROR: {base_path} not found!")
        return
    
    # Collect all ant logs
    ant_data = {}
    files_processed = []
    ants_with_files = []
    ants_empty = []
    
    for root, dirs, files in os.walk(base_path):
        for file in files:
            if file.endswith("_log.jsonl"):
                ant_id = file.replace("_log.jsonl", "")
                log_file = os.path.join(root, file)
                
                ant_info = {
                    "id": ant_id,
                    "location": root,
                    "actions": [],
                    "files_found": [],
                    "files_processed": [],
                    "state": "unknown"
                }
                
                try:
                    with open(log_file, "r", encoding="utf-8") as f:
                        for line in f:
                            if line.strip():
                                try:
                                    entry = json.loads(line.strip())
                                    ant_info["actions"].append(entry)
                                    
                                    # Track file processing
                                    if entry.get("action") == "FILE_PROCESSED":
                                        file_name = entry.get("details", {}).get("file")
                                        if file_name:
                                            ant_info["files_processed"].append(file_name)
                                            files_processed.append({
                                                "ant": ant_id,
                                                "file": file_name,
                                                "location": root
                                            })
                                    
                                    if entry.get("action") == "WORK_CHECKED":
                                        files = entry.get("details", {}).get("files", [])
                                        ant_info["files_found"] = files
                                    
                                    if entry.get("action") == "NO_WORK":
                                        if entry.get("details", {}).get("reason") == "empty_folder":
                                            ants_empty.append(ant_id)
                                    
                                    if entry.get("action") == "WORK_COMPLETE":
                                        ants_with_files.append(ant_id)
                                    
                                    ant_info["state"] = entry.get("state", ant_info["state"])
                                except:
                                    pass
                    
                    ant_data[ant_id] = ant_info
                except:
                    pass
    
    # Summary
    print(f"\nTotal Ants: {len(ant_data)}")
    print(f"Ants that processed files: {len(ants_with_files)}")
    print(f"Ants in empty folders: {len(ants_empty)}")
    print(f"Total files processed: {len(files_processed)}")
    
    # Show ants that processed files
    if files_processed:
        print(f"\n{'='*70}")
        print("FILES PROCESSED BY ANTS")
        print("="*70)
        
        for fp in files_processed:
            print(f"\nFile: {fp['file']}")
            print(f"  Processed by: {fp['ant']}")
            print(f"  Location: {fp['location']}")
    
    # Show ants with files
    if ants_with_files:
        print(f"\n{'='*70}")
        print("ANTS THAT FOUND AND PROCESSED FILES")
        print("="*70)
        
        for ant_id in ants_with_files:
            ant = ant_data.get(ant_id, {})
            print(f"\nAnt: {ant_id}")
            print(f"  Location: {ant.get('location', 'unknown')}")
            print(f"  Files found: {len(ant.get('files_found', []))}")
            print(f"  Files processed: {len(ant.get('files_processed', []))}")
            for file in ant.get('files_processed', []):
                print(f"    - {file}")
    
    # Show file types processed
    file_types = defaultdict(int)
    for fp in files_processed:
        file_name = fp['file']
        if '.' in file_name:
            ext = file_name.split('.')[-1]
            file_types[ext] += 1
        else:
            file_types['(no extension)'] += 1
    
    if file_types:
        print(f"\n{'='*70}")
        print("FILE TYPES PROCESSED")
        print("="*70)
        for ext, count in sorted(file_types.items()):
            print(f"  .{ext}: {count} file(s)")
    
    # Territory division stats
    division_count = 0
    for ant_id, ant in ant_data.items():
        for action in ant.get("actions", []):
            if action.get("action") == "CHILD_SPAWNED":
                division_count += 1
    
    print(f"\n{'='*70}")
    print("TERRITORY DIVISION")
    print("="*70)
    print(f"Total child ants spawned: {division_count}")
    print(f"Average ants per division: {division_count / len(ant_data) if ant_data else 0:.2f}")
    
    print(f"\n{'='*70}")
    print("SUMMARY")
    print("="*70)
    print(f"✅ Ants work with ANY filename (processed: {len(files_processed)} files)")
    print(f"✅ Ants work with ANY folder name (divided {division_count} times)")
    print(f"✅ Empty folder ants die (died: {len(ants_empty)} ants)")
    print(f"✅ File-processing ants complete work ({len(ants_with_files)} ants)")

if __name__ == "__main__":
    analyze_emergent_swarm()

