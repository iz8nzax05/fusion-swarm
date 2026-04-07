import os
import random
import time

def find_project_root():
    """Find project root directory (where core/ or ants/ exists)"""
    # Start from current file location
    current = os.path.dirname(os.path.abspath(__file__))
    max_levels = 10
    levels = 0
    
    while current and levels < max_levels:
        # Check for project markers
        if (os.path.exists(os.path.join(current, "core")) or 
            os.path.exists(os.path.join(current, "ants")) or
            os.path.exists(os.path.join(current, "core.py"))):
            return current
        parent = os.path.dirname(current)
        if parent == current:
            break
        current = parent
        levels += 1
    
    # Fallback: go up one level from tools/ to get project root
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(script_dir)  # Go up from tools/
    return project_root

def create_nested_folder_mess(base_path="test_environment", max_depth=5, max_folders_per_level=4):
    """
    Creates a nested mess of folders for testing the fusion swarm
    Always creates in project root, not outside
    """
    # Find project root and create path there
    project_root = find_project_root()
    full_base_path = os.path.join(project_root, base_path)
    
    if not os.path.exists(full_base_path):
        os.makedirs(full_base_path)
    
    def create_folders_recursive(current_path, current_depth):
        if current_depth >= max_depth:
            return
        
        # Create 1-4 folders at this level
        num_folders = random.randint(1, max_folders_per_level)
        
        for i in range(num_folders):
            folder_name = f"folder_{current_depth}_{i}"
            folder_path = os.path.join(current_path, folder_name)
            
            try:
                os.makedirs(folder_path, exist_ok=True)
                print(f"Created: {folder_path}")
                
                # Recursively create deeper folders
                create_folders_recursive(folder_path, current_depth + 1)
                
            except Exception as e:
                print(f"Error creating {folder_path}: {e}")
    
    print(f"Creating nested folder structure in: {full_base_path}")
    print(f"  (Project root: {project_root})")
    create_folders_recursive(full_base_path, 0)
    
    return full_base_path

def add_test_file(base_path="test_environment"):
    """
    Adds a pass.txt file somewhere in the nested structure
    """
    # Find all folders in the structure
    all_folders = []
    for root, dirs, files in os.walk(base_path):
        all_folders.append(root)
    
    if all_folders:
        # Pick a random folder (not the root)
        target_folder = random.choice(all_folders[1:]) if len(all_folders) > 1 else all_folders[0]
        
        # Create pass.txt file
        pass_file = os.path.join(target_folder, "pass.txt")
        with open(pass_file, "w") as f:
            f.write("This is the target file that ants need to find!")
        
        print(f"Created pass.txt in: {target_folder}")
        return target_folder
    
    return None

def add_random_files(base_path="test_environment", file_count=10):
    """
    Adds random test files to various folders in the structure
    Files have random names to test that ants work with any filename
    """
    # Find all folders in the structure
    all_folders = []
    for root, dirs, files in os.walk(base_path):
        all_folders.append(root)
    
    if not all_folders:
        return []
    
    # Random file names and extensions
    file_names = [
        "data", "info", "document", "report", "notes", "log", "output",
        "input", "config", "settings", "temp", "backup", "archive"
    ]
    extensions = [".txt", ".dat", ".log", ".json", ".csv", ".xml", ".md", ""]
    
    created_files = []
    
    # Add files to random folders
    for i in range(file_count):
        if not all_folders:
            break
        
        # Pick random folder
        target_folder = random.choice(all_folders)
        
        # Generate random filename
        name = random.choice(file_names)
        ext = random.choice(extensions)
        # Add random number to make unique
        filename = f"{name}_{random.randint(100, 999)}{ext}"
        
        file_path = os.path.join(target_folder, filename)
        
        # Create file with some content
        content = f"Test file created at {time.time()}\nRandom data: {random.randint(1000, 9999)}"
        with open(file_path, "w") as f:
            f.write(content)
        
        created_files.append(file_path)
        print(f"Created: {file_path}")
    
    return created_files

if __name__ == "__main__":
    # Generate the folder mess
    base_dir = create_nested_folder_mess()
    
    # Add the test file
    target_location = add_test_file(base_dir)
    
    print(f"\nFolder mess created!")
    print(f"Base directory: {base_dir}")
    print(f"Target file location: {target_location}")
    print(f"\nReady for ant deployment!")
