"""
Fresh Test Setup
Cleans up old test environment and creates a fresh one with target file
"""
import os
import sys

# Add parent directory to path to import from tools
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from tools.cleanup_test_environment import cleanup_all
from tools.folder_generator import create_nested_folder_mess, add_test_file

def find_project_root():
    """Find project root directory"""
    # Start from current file location
    current = os.path.dirname(os.path.abspath(__file__))
    max_levels = 10
    levels = 0
    
    while current and levels < max_levels:
        if (os.path.exists(os.path.join(current, "core")) or 
            os.path.exists(os.path.join(current, "ants")) or
            os.path.exists(os.path.join(current, "core.py"))):
            return current
        parent = os.path.dirname(current)
        if parent == current:
            break
        current = parent
        levels += 1
    
    # Fallback: go up one level from setup/ to get project root
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(script_dir)
    return project_root

def create_fresh_test_environment():
    """Create a completely fresh test environment"""
    print("="*70)
    print("FRESH TEST ENVIRONMENT SETUP")
    print("="*70)
    
    # Find project root
    project_root = find_project_root()
    print(f"\nProject root: {project_root}")
    
    # Step 1: Cleanup
    print("\n[1/3] Cleaning up old test files...")
    cleanup_all()
    
    # Step 2: Remove old test_environment if it exists (in project root)
    print("\n[2/3] Removing old test_environment...")
    test_env = os.path.join(project_root, "test_environment")
    if os.path.exists(test_env):
        try:
            import shutil
            shutil.rmtree(test_env)
            print(f"  ✅ Removed {test_env}")
        except Exception as e:
            print(f"  ⚠️  Error removing {test_env}: {e}")
    else:
        print(f"  ℹ️  test_environment doesn't exist (already clean)")
    
    # Step 3: Generate fresh environment
    print("\n[3/3] Generating fresh test environment...")
    try:
        # Change to project root to ensure correct working directory
        original_cwd = os.getcwd()
        os.chdir(project_root)
        
        try:
            base_dir = create_nested_folder_mess(
                base_path="test_environment",  # Will be created in project root
                max_depth=5,
                max_folders_per_level=4
            )
        finally:
            os.chdir(original_cwd)  # Restore original directory
        print(f"  ✅ Created folder structure in {base_dir}")
        
        # Add target file
        target_location = add_test_file(base_dir)
        if target_location:
            print(f"  ✅ Added pass.txt to: {target_location}")
        else:
            print(f"  ⚠️  Could not add pass.txt")
        
        # Add random files to various folders
        from tools.folder_generator import add_random_files
        random_files = add_random_files(base_dir, file_count=15)
        if random_files:
            print(f"  ✅ Added {len(random_files)} random files to various folders")
        
        print("\n" + "="*70)
        print("✅ FRESH TEST ENVIRONMENT READY!")
        print("="*70)
        print(f"Base directory: {os.path.abspath(base_dir)}")
        print(f"Target file: {target_location}")
        print("\nYou can now run: python tests/test_emergent_swarm.py")
        
        return base_dir, target_location
        
    except Exception as e:
        print(f"\n❌ ERROR: Failed to create test environment: {e}")
        return None, None

if __name__ == "__main__":
    create_fresh_test_environment()

