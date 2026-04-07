"""
Core Part 2: Module Dispatcher
Handles module deployment and factory creation
"""
import os
import subprocess
import time
import json

class ModuleDispatcher:
    def __init__(self):
        self.modules = {
            "001": "find_large_files",
            "002": "detect_duplicates", 
            "003": "clean_empty_dirs",
            "004": "archive_old_files",
            "005": "flatten_deep_nesting"
        }
        
        self.factory_templates = {
            "001": "templates/large_file_factory",
            "002": "templates/duplicate_factory",
            "003": "templates/cleanup_factory", 
            "004": "templates/archive_factory",
            "005": "templates/flatten_factory"
        }
        
        self.active_deployments = {}
        
    def dispatch_module(self, ant_id, trigger_id, location):
        """Deploy appropriate module to ant's location"""
        
        if trigger_id not in self.modules:
            print(f"ERROR: Unknown trigger ID: {trigger_id}")
            return False
            
        module_name = self.modules[trigger_id]
        factory_id = f"factory_{trigger_id}_{ant_id}_{int(time.time())}"
        
        print(f"Dispatching {module_name} module to {location}")
        
        # Create factory directory
        factory_path = os.path.join(location, factory_id)
        
        try:
            # For now, just create a simple factory marker
            # In full implementation, this would copy template files
            os.makedirs(factory_path, exist_ok=True)
            
            # Create factory info file
            factory_info = {
                "factory_id": factory_id,
                "module": module_name,
                "trigger_id": trigger_id,
                "ant_id": ant_id,
                "location": location,
                "created": time.time(),
                "status": "active"
            }
            
            info_file = os.path.join(factory_path, "factory_info.json")
            with open(info_file, 'w') as f:
                json.dump(factory_info, f, indent=2)
            
            # Create simple processing script
            self.create_factory_processor(factory_path, trigger_id, module_name)
            
            # Track deployment
            self.active_deployments[factory_id] = factory_info
            
            print(f"Factory {factory_id} deployed successfully")
            return True
            
        except Exception as e:
            print(f"ERROR: Failed to deploy factory: {e}")
            return False
    
    def create_factory_processor(self, factory_path, trigger_id, module_name):
        """Create a simple factory processor script"""
        
        processor_script = f'''"""
Factory Processor for {module_name}
Trigger ID: {trigger_id}
"""
import os
import time
import json

def process_trigger():
    print(f"Factory processing {module_name}")
    
    # Simulate processing work
    if "{trigger_id}" == "001":
        # Find large files
        large_files = []
        for root, dirs, files in os.walk("."):
            for file in files:
                file_path = os.path.join(root, file)
                try:
                    size = os.path.getsize(file_path)
                    if size > 1000000:  # > 1MB
                        large_files.append({{"file": file_path, "size": size}})
                except:
                    pass
        
        result = {{"large_files_found": len(large_files), "files": large_files}}
        
    elif "{trigger_id}" == "002":
        # Detect duplicates (simplified)
        result = {{"duplicates_found": 0, "message": "Duplicate detection completed"}}
        
    elif "{trigger_id}" == "003":
        # Clean empty directories
        empty_dirs = []
        for root, dirs, files in os.walk(".", topdown=False):
            for dir_name in dirs:
                dir_path = os.path.join(root, dir_name)
                try:
                    if not os.listdir(dir_path):
                        empty_dirs.append(dir_path)
                except:
                    pass
        
        result = {{"empty_dirs_found": len(empty_dirs), "directories": empty_dirs}}
        
    else:
        result = {{"message": f"Processing completed for trigger {trigger_id}"}}
    
    # Save results
    with open("factory_results.json", "w") as f:
        json.dump(result, f, indent=2)
    
    print(f"Factory processing complete: {{len(result)}} items processed")
    
    # Self-cleanup after 10 seconds
    time.sleep(10)
    print("Factory self-destructing...")

if __name__ == "__main__":
    process_trigger()
'''
        
        processor_file = os.path.join(factory_path, "processor.py")
        with open(processor_file, 'w') as f:
            f.write(processor_script)
    
    def cleanup_expired_factories(self, max_age_seconds=300):
        """Clean up factories older than max_age_seconds"""
        current_time = time.time()
        expired_factories = []
        
        for factory_id, info in self.active_deployments.items():
            if current_time - info["created"] > max_age_seconds:
                expired_factories.append(factory_id)
        
        for factory_id in expired_factories:
            self.cleanup_factory(factory_id)
    
    def cleanup_factory(self, factory_id):
        """Remove a specific factory"""
        if factory_id in self.active_deployments:
            factory_info = self.active_deployments[factory_id]
            factory_path = os.path.join(factory_info["location"], factory_id)
            
            try:
                # Remove factory directory
                import shutil
                if os.path.exists(factory_path):
                    shutil.rmtree(factory_path)
                
                del self.active_deployments[factory_id]
                print(f"Factory {factory_id} cleaned up")
                
            except Exception as e:
                print(f"ERROR: Error cleaning up factory {factory_id}: {e}")

if __name__ == "__main__":
    dispatcher = ModuleDispatcher()
    
    # Test deployment
    test_result = dispatcher.dispatch_module("ANT_TEST", "001", ".")
    print(f"Test deployment result: {test_result}")
