"""
Fusion Swarm Demo Launcher
Starts the complete system for testing
"""
import subprocess
import time
import os
import threading

def start_core_system():
    """Start the core system in background"""
    print("Starting Fusion Core System...")
    process = subprocess.Popen([
        "python", "core.py"
    ], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    
    time.sleep(2)  # Give core time to start
    return process

def start_ant_deployment():
    """Deploy ants into the test environment"""
    print("Deploying ants...")
    process = subprocess.Popen([
        "python", "Make_ants_starter.py"
    ], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    
    return process

def monitor_system():
    """Monitor the system status"""
    print("Monitoring system...")
    
    # Check for signal file
    signal_file = "ant_signals.txt"
    
    for i in range(30):  # Monitor for 30 seconds
        if os.path.exists(signal_file):
            try:
                with open(signal_file, 'r') as f:
                    signals = f.read().strip()
                if signals:
                    print(f"Signals detected:\n{signals}")
            except:
                pass
        
        # Check for ant markers
        ant_markers = []
        for root, dirs, files in os.walk("test_environment"):
            for file in files:
                if file.startswith("ANT_") and file.endswith("_marker.txt"):
                    ant_markers.append(os.path.join(root, file))
        
        if ant_markers:
            print(f"Active ant markers: {len(ant_markers)}")
        
        # Check for factories
        factories = []
        for root, dirs, files in os.walk("test_environment"):
            for dir_name in dirs:
                if dir_name.startswith("factory_"):
                    factories.append(os.path.join(root, dir_name))
        
        if factories:
            print(f"Active factories: {len(factories)}")
        
        time.sleep(1)

def main():
    print("Fusion Swarm Demo Starting...")
    print("=" * 50)
    
    # Start core system
    core_process = start_core_system()
    
    try:
        # Deploy ants
        ant_process = start_ant_deployment()
        
        # Monitor the system
        monitor_system()
        
        # Wait for ant deployment to complete
        ant_stdout, ant_stderr = ant_process.communicate(timeout=60)
        
        print("\nAnt Deployment Results:")
        print("STDOUT:", ant_stdout)
        if ant_stderr:
            print("STDERR:", ant_stderr)
        
        # Check final results
        print("\nChecking for target file discovery...")
        if os.path.exists("ant_signals.txt"):
            with open("ant_signals.txt", 'r') as f:
                signals = f.read()
                if "002" in signals:  # Trigger 002 is finding pass.txt
                    print("SUCCESS: Ants found the target file!")
                else:
                    print("Target file not found by ants")
        
    except Exception as e:
        print(f"ERROR: Error during demo: {e}")
    
    finally:
        # Cleanup
        print("\nCleaning up...")
        try:
            core_process.terminate()
            core_process.wait(timeout=5)
        except:
            core_process.kill()
        
        print("Demo completed!")

if __name__ == "__main__":
    main()
