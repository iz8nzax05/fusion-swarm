"""
View Ant Action Logs
Shows all actions performed by ants in an easy-to-read format.
"""
import os
import json
import sys
from datetime import datetime
from collections import defaultdict

def find_log_files(base_path="."):
    """Find all ant action log files"""
    log_files = []
    for root, dirs, files in os.walk(base_path):
        for file in files:
            if file.endswith("_actions.log"):
                log_files.append(os.path.join(root, file))
    return log_files

def read_log_file(log_file):
    """Read and parse a log file"""
    entries = []
    try:
        with open(log_file, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        entry = json.loads(line)
                        entries.append(entry)
                    except json.JSONDecodeError:
                        pass
    except Exception as e:
        print(f"Error reading {log_file}: {e}")
    return entries

def format_timestamp(timestamp_str):
    """Format ISO timestamp to readable format"""
    try:
        dt = datetime.fromisoformat(timestamp_str)
        return dt.strftime("%Y-%m-%d %H:%M:%S")
    except:
        return timestamp_str

def print_log_summary(log_files):
    """Print summary of all logs"""
    print("="*70)
    print("ANT ACTION LOG VIEWER")
    print("="*70)
    print(f"Found {len(log_files)} log file(s)\n")
    
    if not log_files:
        print("No log files found. Run an ant test first!")
        return
    
    all_entries = []
    ant_stats = defaultdict(lambda: {
        "total_actions": 0,
        "action_types": defaultdict(int),
        "errors": 0,
        "first_action": None,
        "last_action": None,
        "parent_ant": None,
        "children_ants": []
    })
    
    # Track parent-child relationships
    parent_child_map = {}
    
    # Read all logs
    for log_file in log_files:
        entries = read_log_file(log_file)
        all_entries.extend(entries)
        
        for entry in entries:
            ant_id = entry.get("ant_id", "UNKNOWN")
            action = entry.get("action", "UNKNOWN")
            result = entry.get("result", "success")
            timestamp = entry.get("timestamp", "")
            details = entry.get("details", {})
            
            stats = ant_stats[ant_id]
            stats["total_actions"] += 1
            stats["action_types"][action] += 1
            if result != "success":
                stats["errors"] += 1
            
            if not stats["first_action"] or timestamp < stats["first_action"]:
                stats["first_action"] = timestamp
            if not stats["last_action"] or timestamp > stats["last_action"]:
                stats["last_action"] = timestamp
            
            # Track parent-child relationships
            if action == "SPAWN_INFO":
                parent_ant = details.get("parent_ant")
                child_ant = details.get("child_ant")
                if parent_ant and child_ant:
                    parent_child_map[child_ant] = parent_ant
                    if parent_ant in ant_stats:
                        ant_stats[parent_ant]["children_ants"].append(child_ant)
                    if child_ant in ant_stats:
                        ant_stats[child_ant]["parent_ant"] = parent_ant
    
    # Update parent info in stats
    for child_ant, parent_ant in parent_child_map.items():
        if child_ant in ant_stats:
            ant_stats[child_ant]["parent_ant"] = parent_ant
    
    # Print summary by ant
    print("SUMMARY BY ANT:")
    print("-"*70)
    for ant_id, stats in sorted(ant_stats.items()):
        print(f"\nAnt: {ant_id}")
        if stats['parent_ant']:
            print(f"  👶 Child of: {stats['parent_ant']}")
        if stats['children_ants']:
            print(f"  👨 Parent of: {', '.join(stats['children_ants'])}")
        print(f"  Total Actions: {stats['total_actions']}")
        print(f"  Errors: {stats['errors']}")
        if stats['first_action']:
            print(f"  First Action: {format_timestamp(stats['first_action'])}")
            print(f"  Last Action: {format_timestamp(stats['last_action'])}")
        print(f"  Action Types:")
        for action_type, count in sorted(stats['action_types'].items()):
            print(f"    - {action_type}: {count}")
    
    # Print detailed log
    print("\n" + "="*70)
    print("DETAILED ACTION LOG")
    print("="*70)
    
    # Sort by timestamp
    all_entries.sort(key=lambda x: x.get("timestamp", ""))
    
    for entry in all_entries:
        timestamp = format_timestamp(entry.get("timestamp", ""))
        ant_id = entry.get("ant_id", "UNKNOWN")
        action = entry.get("action", "UNKNOWN")
        details = entry.get("details", {})
        result = entry.get("result", "success")
        
        # Format details
        details_str = ""
        if isinstance(details, dict):
            details_str = ", ".join([f"{k}={v}" for k, v in details.items() if k != "files"])
        else:
            details_str = str(details)
        
        # Result indicator
        result_indicator = "✅" if result == "success" else "❌"
        
        print(f"{result_indicator} [{timestamp}] {ant_id:20} | {action:20} | {details_str}")
    
    # Statistics
    print("\n" + "="*70)
    print("STATISTICS")
    print("="*70)
    print(f"Total Ants: {len(ant_stats)}")
    print(f"Total Actions: {len(all_entries)}")
    
    # Action type breakdown
    action_counts = defaultdict(int)
    for entry in all_entries:
        action_counts[entry.get("action", "UNKNOWN")] += 1
    
    print(f"\nAction Type Breakdown:")
    for action_type, count in sorted(action_counts.items(), key=lambda x: -x[1]):
        print(f"  {action_type:30} : {count:4}")

def main():
    base_path = sys.argv[1] if len(sys.argv) > 1 else "."
    log_files = find_log_files(base_path)
    print_log_summary(log_files)

if __name__ == "__main__":
    main()

