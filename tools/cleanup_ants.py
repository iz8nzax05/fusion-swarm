"""
Cleanup script to remove orphaned ant files and other test artifacts
"""
import os
import glob

def find_ant_files(base_path="."):
    """Find all ant Python files"""
    ant_files = []
    for root, dirs, files in os.walk(base_path):
        for file in files:
            if file.startswith("ANT_") and file.endswith(".py"):
                ant_files.append(os.path.join(root, file))
    return ant_files

def find_ant_markers(base_path="."):
    """Find all ant marker files"""
    marker_files = []
    for root, dirs, files in os.walk(base_path):
        for file in files:
            if file.endswith("_marker.txt") and "ANT_" in file:
                marker_files.append(os.path.join(root, file))
    return marker_files

def find_factory_dirs(base_path="."):
    """Find all factory directories"""
    factory_dirs = []
    for root, dirs, files in os.walk(base_path):
        for dir_name in dirs:
            if dir_name.startswith("factory_"):
                factory_dirs.append(os.path.join(root, dir_name))
    return factory_dirs

def cleanup_files(file_list, file_type):
    """Remove a list of files"""
    removed = 0
    for file_path in file_list:
        try:
            if os.path.isfile(file_path):
                os.remove(file_path)
                print(f"Removed {file_type}: {file_path}")
                removed += 1
            elif os.path.isdir(file_path):
                import shutil
                shutil.rmtree(file_path)
                print(f"Removed {file_type} directory: {file_path}")
                removed += 1
        except Exception as e:
            print(f"ERROR: Failed to remove {file_path}: {e}")
    return removed

def main():
    print("Scanning for orphaned ant files and artifacts...")
    print("=" * 50)
    
    # Find all ant files
    ant_files = find_ant_files()
    print(f"\nFound {len(ant_files)} ant file(s):")
    for ant_file in ant_files:
        print(f"  - {ant_file}")
    
    # Find all marker files
    marker_files = find_ant_markers()
    print(f"\nFound {len(marker_files)} marker file(s):")
    for marker in marker_files:
        print(f"  - {marker}")
    
    # Find all factory directories
    factory_dirs = find_factory_dirs()
    print(f"\nFound {len(factory_dirs)} factory directory(ies):")
    for factory in factory_dirs:
        print(f"  - {factory}")
    
    # Check for signal file
    signal_file = "ant_signals.txt"
    if os.path.exists(signal_file):
        print(f"\nFound signal file: {signal_file}")
    
    # Ask for confirmation
    total_items = len(ant_files) + len(marker_files) + len(factory_dirs)
    if total_items == 0:
        print("\nNo orphaned files found! System is clean.")
        return
    
    print(f"\nTotal items to clean: {total_items}")
    response = input("Remove all orphaned files? (y/n): ").strip().lower()
    
    if response == 'y':
        removed_ants = cleanup_files(ant_files, "ant file")
        removed_markers = cleanup_files(marker_files, "marker file")
        removed_factories = cleanup_files(factory_dirs, "factory")
        
        print(f"\nCleanup complete!")
        print(f"  - Removed {removed_ants} ant file(s)")
        print(f"  - Removed {removed_markers} marker file(s)")
        print(f"  - Removed {removed_factories} factory directory(ies)")
        
        # Optionally clear signal file
        if os.path.exists(signal_file):
            clear_signal = input(f"\nClear signal file ({signal_file})? (y/n): ").strip().lower()
            if clear_signal == 'y':
                try:
                    open(signal_file, 'w').close()
                    print(f"Signal file cleared.")
                except Exception as e:
                    print(f"ERROR: Failed to clear signal file: {e}")
    else:
        print("Cleanup cancelled.")

if __name__ == "__main__":
    main()

