"""
Fusion Swarm Visualizer
Real-time visualization of ants moving through folder tree
"""
import os
import json
import time
import sys
import tkinter as tk
from tkinter import ttk
from pathlib import Path
from collections import defaultdict
import threading
from datetime import datetime

class SwarmVisualizer:
    def __init__(self, root_path="test_environment", enable_logging=True):
        self.root_path = root_path
        self.ant_locations = {}  # ant_id -> current location
        self.ant_states = {}  # ant_id -> state
        self.folder_tree = {}
        self.ant_history = defaultdict(list)  # ant_id -> list of locations visited
        self.files_in_folders = {}  # folder -> list of files
        self.running = True
        self.enable_logging = enable_logging
        self.log_file = None
        self.root = None  # Tkinter root - created in run() method
        
        # Setup logging
        if self.enable_logging:
            self.setup_logging()
        
        # Build folder tree
        self.build_tree()
        
        # Don't create GUI here - wait until run() is called
        # This ensures Tkinter runs in the main thread
    
    def setup_logging(self):
        """Setup logging to file"""
        try:
            # Find project root
            project_root = self.find_project_root()
            if project_root:
                log_dir = os.path.join(project_root, "logs")
                os.makedirs(log_dir, exist_ok=True)
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                self.log_file = os.path.join(log_dir, f"visualizer_{timestamp}.log")
                # Don't log immediately - wait until we're in main loop
                # self.log("Visualizer started", {"root_path": self.root_path})
        except Exception as e:
            # Silently disable logging if it fails (common in subprocess)
            self.enable_logging = False
    
    def log(self, message, data=None):
        """Log a message with optional data"""
        if not self.enable_logging or not self.log_file:
            return
        
        try:
            timestamp = datetime.now().isoformat()
            log_entry = {
                "timestamp": timestamp,
                "message": message,
                "data": data
            }
            
            with open(self.log_file, "a", encoding="utf-8") as f:
                f.write(json.dumps(log_entry) + "\n")
        except:
            pass  # Don't crash if logging fails
    
    def _on_mousewheel(self, event):
        """Handle mouse wheel scrolling"""
        if event.delta:
            self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        else:
            if event.num == 4:
                self.canvas.yview_scroll(-1, "units")
            elif event.num == 5:
                self.canvas.yview_scroll(1, "units")
        
    def build_tree(self):
        """Build folder tree structure"""
        if not os.path.exists(self.root_path):
            return
        
        def scan_folder(path, depth=0):
            if depth > 10:  # Safety limit
                return {}
            
            tree = {
                "path": path,
                "name": os.path.basename(path) or self.root_path,
                "children": [],
                "files": [],
                "has_ant": False,
                "ant_id": None,
                "ant_state": None,
                "has_files": False
            }
            
            try:
                items = os.listdir(path)
                for item in items:
                    item_path = os.path.join(path, item)
                    if os.path.isdir(item_path):
                        # Skip ant-related and factory directories
                        if not (item.startswith("ANT_") or item.startswith("factory_") or item.endswith("_marker.txt")):
                            child = scan_folder(item_path, depth + 1)
                            if child:
                                tree["children"].append(child)
                    elif os.path.isfile(item_path):
                        # Skip ant logs and markers
                        if not (item.endswith("_log.jsonl") or item.endswith("_territory.txt")):
                            tree["files"].append(item)
                            tree["has_files"] = True
            except:
                pass
            
            return tree
        
        self.folder_tree = scan_folder(self.root_path)
        self.files_in_folders = self._collect_files(self.folder_tree)
    
    def _collect_files(self, node):
        """Collect all files in tree"""
        files = {}
        if node["files"]:
            files[node["path"]] = node["files"]
        for child in node["children"]:
            files.update(self._collect_files(child))
        return files
    
    def find_project_root(self):
        """Find project root to locate ant_signals.txt"""
        # Try to find project root (where core/ or ants/ exists)
        current = os.path.abspath(self.root_path)
        max_levels = 15
        levels = 0
        
        while current and levels < max_levels:
            if (os.path.exists(os.path.join(current, "core")) or 
                os.path.exists(os.path.join(current, "ants")) or
                os.path.exists(os.path.join(current, "ant_signals.txt"))):
                return current
            parent = os.path.dirname(current)
            if parent == current:
                break
            current = parent
            levels += 1
        
        # Fallback: try from script location
        script_dir = os.path.dirname(os.path.abspath(__file__))
        project_root = os.path.dirname(script_dir)  # Go up from viewers/
        if os.path.exists(os.path.join(project_root, "ant_signals.txt")):
            return project_root
        
        return None
    
    def monitor_ants(self):
        """Monitor ant signals from ant_signals.txt - signal-only system"""
        while self.running:
            try:
                # Find project root to get signal file
                project_root = self.find_project_root()
                if not project_root:
                    time.sleep(1)
                    continue
                
                signal_file = os.path.join(project_root, "ant_signals.txt")
                if not os.path.exists(signal_file):
                    time.sleep(1)
                    continue
                
                # Clear old data
                new_ant_locations = {}
                new_ant_states = {}
                dead_ants = set()
                
                # Read signals and process them in order
                # We'll track the LATEST state of each ant (not all historical signals)
                # For performance, only read last 1000 lines if file is huge
                try:
                    with open(signal_file, "r", encoding="utf-8") as f:
                        all_lines = f.readlines()
                    
                    # If file is huge, only process recent signals (last 1000 lines)
                    # This is much faster and still accurate since we only need latest state
                    if len(all_lines) > 1000:
                        lines = all_lines[-1000:]  # Last 1000 lines
                    else:
                        lines = all_lines
                    
                    # Process signals in order - later signals override earlier ones
                    # This way we get the latest state of each ant
                    for line in lines:
                        line = line.strip()
                        if not line:
                            continue
                        
                        try:
                            # Parse JSON signal
                            signal_data = json.loads(line)
                            ant_id = signal_data.get("ant_id", "")
                            signal_type = signal_data.get("signal_type", "")
                            location = signal_data.get("location", "")
                            state = signal_data.get("state", "unknown")
                            
                            # Track dead ants - if ant dies, remove it
                            if signal_type == "ANT_DIED":
                                dead_ants.add(ant_id)
                                # Remove from tracking if it was there
                                if ant_id in new_ant_locations:
                                    del new_ant_locations[ant_id]
                                if ant_id in new_ant_states:
                                    del new_ant_states[ant_id]
                                continue
                            
                            # Only track active ants (not dead ones)
                            if ant_id and ant_id not in dead_ants:
                                # Update with latest signal (later signals override earlier ones)
                                new_ant_locations[ant_id] = location
                                new_ant_states[ant_id] = state
                                
                                # Track history
                                if ant_id not in self.ant_history:
                                    self.ant_history[ant_id] = []
                                if location and location not in self.ant_history[ant_id]:
                                    self.ant_history[ant_id].append(location)
                        except json.JSONDecodeError:
                            # Try old format for backwards compatibility
                            try:
                                parts = line.split(":", 4)
                                if len(parts) >= 3:
                                    ant_id = parts[0]
                                    signal_type = parts[1]
                                    location = parts[3] if len(parts) > 3 else ""
                                    state = parts[4] if len(parts) > 4 else "unknown"
                                    
                                    if signal_type == "ANT_DIED":
                                        dead_ants.add(ant_id)
                                        if ant_id in new_ant_locations:
                                            del new_ant_locations[ant_id]
                                        if ant_id in new_ant_states:
                                            del new_ant_states[ant_id]
                                        continue
                                    
                                    if ant_id and ant_id not in dead_ants:
                                        new_ant_locations[ant_id] = location
                                        new_ant_states[ant_id] = state
                            except:
                                continue
                        except Exception as e:
                            # Skip malformed signals
                            continue
                    
                    # Update with new data (only active ants)
                    if self.enable_logging:
                        added_ants = set(new_ant_locations.keys()) - set(self.ant_locations.keys())
                        removed_ants = set(self.ant_locations.keys()) - set(new_ant_locations.keys())
                        if added_ants:
                            self.log("Ants added", {"count": len(added_ants), "ant_ids": list(added_ants)})
                        if removed_ants:
                            self.log("Ants removed", {"count": len(removed_ants), "ant_ids": list(removed_ants)})
                    
                    self.ant_locations = new_ant_locations
                    self.ant_states = new_ant_states
                    
                except Exception as e:
                    if self.enable_logging:
                        self.log("Error reading signals", {"error": str(e)})
                
            except:
                pass
            
            time.sleep(1)  # Check every second
    
    def update_tree_with_ants(self, node):
        """Update tree nodes with ant information"""
        node["has_ant"] = False
        node["ant_id"] = None
        node["ant_state"] = None
        
        # Check if any ant is in this folder
        # Normalize paths for comparison (handle trailing slashes, case differences)
        node_path_normalized = os.path.normpath(node["path"]).lower()
        
        matched_ant = None
        for ant_id, location in self.ant_locations.items():
            if not location:
                continue
            # Normalize ant location for comparison
            ant_location_normalized = os.path.normpath(location).lower()
            
            if ant_location_normalized == node_path_normalized:
                node["has_ant"] = True
                node["ant_id"] = ant_id
                node["ant_state"] = self.ant_states.get(ant_id, "unknown")
                matched_ant = ant_id
                break  # Only one ant per folder
        
        # Log if folder has no ant (for debugging) - only log once per folder
        if not node["has_ant"] and self.enable_logging:
            if not hasattr(node, "_logged_no_ant"):
                self.log("Folder has no ant", {
                    "folder": node["path"],
                    "folder_name": node["name"],
                    "normalized_path": node_path_normalized,
                    "total_ants": len(self.ant_locations),
                    "sample_ant_locations": [os.path.normpath(loc).lower() for loc in list(self.ant_locations.values())[:5] if loc]
                })
                node["_logged_no_ant"] = True
        
        # Recursively update children
        for child in node["children"]:
            self.update_tree_with_ants(child)
    
    def draw_tree(self, node, x, y, level=0):
        """Draw folder tree with ants"""
        # Update node with ant info
        self.update_tree_with_ants(node)
        
        # Determine node color
        if node["has_ant"]:
            state = node["ant_state"]
            if state == "WORKING":
                fill_color = "#ffcccc"  # Light red - working
                border_color = "red"
            elif state == "DYING" or state == "DIED":
                fill_color = "#cccccc"  # Gray - dying/dead
                border_color = "gray"
            else:
                fill_color = "#ccffcc"  # Light green - has ant
                border_color = "green"
        elif node["has_files"]:
            fill_color = "#ffffcc"  # Light yellow - has files, no ant
            border_color = "orange"
        else:
            fill_color = "#f0f0f0"  # Light gray - empty
            border_color = "gray"
        
        # Draw folder node
        self.canvas.create_rectangle(
            x, y, x + self.node_width, y + self.node_height,
            fill=fill_color, outline=border_color, width=2
        )
        
        # Folder name (truncate if too long)
        folder_name = node["name"]
        if len(folder_name) > 15:
            folder_name = folder_name[:12] + "..."
        
        self.canvas.create_text(
            x + self.node_width // 2, y + 15,
            text=folder_name, font=("Arial", 9, "bold")
        )
        
        # Ant indicator
        if node["has_ant"]:
            ant_id_short = node["ant_id"].split("_")[-1][:6] if node["ant_id"] else ""
            state_text = node["ant_state"][:8] if node["ant_state"] else ""
            self.canvas.create_text(
                x + self.node_width // 2, y + 28,
                text=f"🐜 {ant_id_short} ({state_text})",
                font=("Arial", 7), fill="darkgreen"
            )
        
        # File count
        if node["files"]:
            file_count = len(node["files"])
            self.canvas.create_text(
                x + self.node_width - 5, y + 5,
                text=f"📄{file_count}", font=("Arial", 7),
                anchor=tk.NE
            )
        
        # Draw children
        if node["children"]:
            # Center children vertically around parent
            total_children_height = len(node["children"]) * self.vertical_spacing
            child_y_start = y - (total_children_height // 2) + (self.node_height // 2)
            
            for i, child in enumerate(node["children"]):
                child_x = x + self.horizontal_spacing
                child_y = child_y_start + (i * self.vertical_spacing)
                
                # Calculate connection points (like PathForge - from node edge to node edge)
                parent_right_x = x + self.node_width
                parent_center_y = y + self.node_height // 2
                child_left_x = child_x
                child_center_y = child_y + self.node_height // 2
                
                # Calculate direction vector for proper line connection
                dx = child_left_x - parent_right_x
                dy = child_center_y - parent_center_y
                distance = (dx**2 + dy**2)**0.5
                
                if distance > 0:
                    # Normalize direction
                    dx_norm = dx / distance
                    dy_norm = dy / distance
                    
                    # Start from parent right edge, end at child left edge
                    start_x = parent_right_x
                    start_y = parent_center_y
                    end_x = child_left_x
                    end_y = child_center_y
                else:
                    # Same position - draw short vertical line
                    start_x = parent_right_x
                    start_y = parent_center_y - 5
                    end_x = child_left_x
                    end_y = child_center_y + 5
                
                # Draw smooth curved line (PathForge style)
                self.canvas.create_line(
                    start_x, start_y,
                    end_x, end_y,
                    fill="#666666", width=2, smooth=True, capstyle=tk.ROUND
                )
                
                # Draw child recursively
                self.draw_tree(child, child_x, child_y, level + 1)
    
    def refresh(self):
        """Refresh the visualization"""
        self.canvas.delete("all")
        self.build_tree()
        
        if self.folder_tree:
            self.draw_tree(self.folder_tree, self.start_x, self.start_y)
        
        # Count only ants that are actually visible in the tree
        # (Some ants might be in locations not in the tree structure)
        visible_ants = 0
        all_folder_paths = set()
        folders_without_ants = []
        
        def collect_paths(node):
            all_folder_paths.add(os.path.normpath(node["path"]).lower())
            for child in node["children"]:
                collect_paths(child)
        
        if self.folder_tree:
            collect_paths(self.folder_tree)
        
        # Count ants that are in visible folders AND are not dead/dying
        ant_locations_normalized = {}
        for ant_id, location in self.ant_locations.items():
            if location:
                location_normalized = os.path.normpath(location).lower()
                ant_locations_normalized[location_normalized] = ant_id
                state = self.ant_states.get(ant_id, "")
                # Only count if in visible folder AND not dead/dying
                if location_normalized in all_folder_paths and state not in ["DIED", "DYING"]:
                    visible_ants += 1
        
        # Find folders without ants
        for folder_path in all_folder_paths:
            if folder_path not in ant_locations_normalized:
                # Find the actual path (not normalized) for display
                folders_without_ants.append(folder_path)
        
        # Total active ants (excluding dead/dying ones)
        total_active = len([aid for aid, state in self.ant_states.items() 
                           if state not in ["DIED", "DYING"]])
        
        # Log folders without ants periodically
        if self.enable_logging and folders_without_ants:
            if not hasattr(self, "_last_log_time") or (time.time() - self._last_log_time) > 5:
                self.log("Folders without ants", {
                    "count": len(folders_without_ants),
                    "folders": folders_without_ants[:10],  # Log first 10
                    "total_folders": len(all_folder_paths),
                    "visible_ants": visible_ants,
                    "total_active_ants": total_active
                })
                self._last_log_time = time.time()
        
        self.status_label.config(
            text=f"Last updated: {time.strftime('%H:%M:%S')} | "
                 f"Visible: {visible_ants} | Active: {total_active} | Uncovered: {len(folders_without_ants)}"
        )
        self.ant_count_label.config(text=f"Visible: {visible_ants} | Active: {total_active} | Uncovered: {len(folders_without_ants)}")
        
        # Update scroll region
        self.canvas.update_idletasks()
        bbox = self.canvas.bbox("all")
        if bbox:
            self.canvas.configure(scrollregion=bbox)
    
    def auto_refresh_loop(self):
        """Auto-refresh loop"""
        if self.auto_refresh.get():
            self.refresh()
        # Use configurable refresh interval (default 500ms = 0.5 seconds)
        interval = self.refresh_interval.get()
        self.root.after(interval, self.auto_refresh_loop)
    
    def run(self):
        """Start the visualizer"""
        # Create Tkinter root here (in main thread when run() is called)
        if self.root is None:
            try:
                self.root = tk.Tk()
                self.root.title("Fusion Swarm Visualizer - Real-Time")
                self.root.geometry("1400x900")
                
                # Now create all GUI elements
                self._create_gui()
            except RuntimeError as e:
                print(f"ERROR: Cannot initialize Tkinter: {e}")
                print("Tkinter must run in the main thread. Make sure you're running this script directly.")
                return
        
        try:
            # Log startup now that we're in main thread
            if self.enable_logging:
                self.log("Visualizer started", {"root_path": self.root_path})
            
            # Schedule initial refresh and auto-refresh after mainloop starts
            self.root.after(100, self.refresh)  # Delay to ensure Tkinter is ready
            self.root.after(200, self.auto_refresh_loop)  # Start auto-refresh after mainloop begins
            
            # Start main loop
            self.root.mainloop()
        except Exception as e:
            print(f"Error in visualizer: {e}")
            import traceback
            traceback.print_exc()
        finally:
            self.running = False
    
    def _create_gui(self):
        """Create GUI elements (called after Tkinter root is created)"""
        # Create main frame with scrollbars
        self.canvas_frame = tk.Frame(self.root)
        self.canvas_frame.pack(fill=tk.BOTH, expand=True)
        
        # Canvas for tree visualization
        self.canvas = tk.Canvas(self.canvas_frame, bg="white", scrollregion=(0, 0, 2000, 2000))
        self.v_scrollbar = ttk.Scrollbar(self.canvas_frame, orient="vertical", command=self.canvas.yview)
        self.h_scrollbar = ttk.Scrollbar(self.canvas_frame, orient="horizontal", command=self.canvas.xview)
        self.canvas.configure(yscrollcommand=self.v_scrollbar.set, xscrollcommand=self.h_scrollbar.set)
        
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.v_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.h_scrollbar.pack(side=tk.BOTTOM, fill=tk.X)
        
        # Status bar
        self.status_frame = tk.Frame(self.root)
        self.status_frame.pack(fill=tk.X, side=tk.BOTTOM)
        
        self.status_label = tk.Label(self.status_frame, text="Initializing...", anchor=tk.W)
        self.status_label.pack(side=tk.LEFT, padx=5)
        
        self.ant_count_label = tk.Label(self.status_frame, text="Ants: 0", anchor=tk.E)
        self.ant_count_label.pack(side=tk.RIGHT, padx=5)
        
        # Control panel
        self.control_frame = tk.Frame(self.root)
        self.control_frame.pack(fill=tk.X, side=tk.TOP)
        
        self.refresh_btn = tk.Button(self.control_frame, text="Refresh Now", command=self.refresh)
        self.refresh_btn.pack(side=tk.LEFT, padx=5, pady=5)
        
        self.auto_refresh = tk.BooleanVar(value=True)
        self.refresh_interval = tk.IntVar(value=500)  # Milliseconds (0.5 seconds default)
        self.auto_check = tk.Checkbutton(self.control_frame, text="Auto-refresh", variable=self.auto_refresh)
        self.auto_check.pack(side=tk.LEFT, padx=5)
        
        # Speed control slider (lower = faster refresh)
        speed_frame = tk.Frame(self.control_frame)
        speed_frame.pack(side=tk.LEFT, padx=5)
        tk.Label(speed_frame, text="Refresh:").pack(side=tk.LEFT)
        speed_scale = tk.Scale(speed_frame, from_=100, to=2000, orient=tk.HORIZONTAL, 
                variable=self.refresh_interval, length=150, resolution=100)
        speed_scale.pack(side=tk.LEFT)
        tk.Label(speed_frame, text="ms").pack(side=tk.LEFT, padx=2)
        
        # Legend
        legend_frame = tk.Frame(self.control_frame)
        legend_frame.pack(side=tk.RIGHT, padx=10)
        
        tk.Label(legend_frame, text="Legend:", font=("Arial", 9, "bold")).pack(side=tk.LEFT, padx=5)
        tk.Label(legend_frame, text="🟢 Ant", fg="green", font=("Arial", 9)).pack(side=tk.LEFT, padx=5)
        tk.Label(legend_frame, text="📁 Folder", font=("Arial", 9)).pack(side=tk.LEFT, padx=5)
        tk.Label(legend_frame, text="📄 File", font=("Arial", 9)).pack(side=tk.LEFT, padx=5)
        tk.Label(legend_frame, text="🔴 Working", fg="red", font=("Arial", 9)).pack(side=tk.LEFT, padx=5)
        tk.Label(legend_frame, text="⚪ Empty", fg="gray", font=("Arial", 9)).pack(side=tk.LEFT, padx=5)
        
        # Drawing parameters
        self.node_width = 120
        self.node_height = 40
        self.horizontal_spacing = 150
        self.vertical_spacing = 80
        self.start_x = 50
        self.start_y = 50
        
        # Mouse wheel scrolling
        def on_mousewheel(event):
            self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        
        def on_mousewheel_linux(event):
            if event.num == 4:
                self.canvas.yview_scroll(-1, "units")
            elif event.num == 5:
                self.canvas.yview_scroll(1, "units")
        
        # Bind mouse wheel for scrolling
        self.canvas.bind_all("<MouseWheel>", on_mousewheel)  # Windows
        self.canvas.bind_all("<Button-4>", on_mousewheel_linux)  # Linux
        self.canvas.bind_all("<Button-5>", on_mousewheel_linux)  # Linux
        
        # Start monitoring thread
        self.monitor_thread = threading.Thread(target=self.monitor_ants, daemon=True)
        self.monitor_thread.start()
        
        # Don't start auto-refresh here - it will be started in run() after mainloop begins

def main():
    import sys
    
    # Default to test_environment in project root
    if len(sys.argv) > 1:
        root_path = sys.argv[1]
    else:
        # Try to find project root (where core/ or ants/ exists)
        script_dir = os.path.dirname(os.path.abspath(__file__))
        project_root = os.path.dirname(script_dir)  # Go up from viewers/
        root_path = os.path.join(project_root, "test_environment")
    
    if not os.path.exists(root_path):
        print(f"ERROR: {root_path} not found!")
        print("Usage: python swarm_visualizer.py [path_to_test_environment]")
        print(f"\nTried: {os.path.abspath(root_path)}")
        print("Make sure test_environment exists or provide a path.")
        return
    
    print("="*70)
    print("FUSION SWARM VISUALIZER")
    print("="*70)
    print(f"Monitoring: {os.path.abspath(root_path)}")
    print("Close window to exit")
    print("="*70)
    
    visualizer = SwarmVisualizer(root_path)
    visualizer.run()

if __name__ == "__main__":
    main()

