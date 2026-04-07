"""
Fusion Swarm Visualizer - Pygame Version
More advanced real-time visualization with animations
"""
import os
import json
import time
import pygame
import math
from pathlib import Path
from collections import defaultdict
from datetime import datetime

class PygameSwarmVisualizer:
    def __init__(self, root_path="test_environment", width=1600, height=1000):
        self.root_path = root_path
        self.width = width
        self.height = height
        
        # Data
        self.folder_tree = {}
        self.ant_locations = {}
        self.ant_states = {}
        self.ant_history = defaultdict(list)
        self.files_in_folders = {}
        self.signals = []
        
        # Visualization
        self.node_positions = {}  # path -> (x, y)
        self.ant_animations = {}  # ant_id -> animation data
        self.camera_x = 0
        self.camera_y = 0
        self.zoom = 1.0
        
        # Build tree
        self.build_tree()
        
        # Initialize Pygame
        pygame.init()
        self.screen = pygame.display.set_mode((self.width, self.height))
        pygame.display.set_caption("Fusion Swarm Visualizer - Real-Time")
        self.clock = pygame.time.Clock()
        self.font_small = pygame.font.Font(None, 20)
        self.font_medium = pygame.font.Font(None, 24)
        self.font_large = pygame.font.Font(None, 32)
        
        self.running = True
        
    def build_tree(self):
        """Build folder tree structure"""
        if not os.path.exists(self.root_path):
            return
        
        def scan_folder(path, depth=0):
            if depth > 10:
                return {}
            
            tree = {
                "path": path,
                "name": os.path.basename(path) or self.root_path,
                "children": [],
                "files": [],
                "has_ant": False,
                "ant_id": None,
                "ant_state": None,
                "has_files": False,
                "depth": depth
            }
            
            try:
                items = os.listdir(path)
                for item in items:
                    item_path = os.path.join(path, item)
                    if os.path.isdir(item_path):
                        if not (item.startswith("ANT_") or item.startswith("factory_") or item.endswith("_marker.txt")):
                            child = scan_folder(item_path, depth + 1)
                            if child:
                                tree["children"].append(child)
                    elif os.path.isfile(item_path):
                        if not (item.endswith("_log.jsonl") or item.endswith("_territory.txt")):
                            tree["files"].append(item)
                            tree["has_files"] = True
            except:
                pass
            
            return tree
        
        self.folder_tree = scan_folder(self.root_path)
        self.calculate_positions()
    
    def calculate_positions(self):
        """Calculate screen positions for tree nodes"""
        self.node_positions = {}
        x_start = 100
        y_start = 100
        x_spacing = 200
        y_spacing = 100
        
        def position_node(node, x, y, level=0):
            self.node_positions[node["path"]] = (x, y)
            
            if node["children"]:
                child_x = x + x_spacing
                child_y_start = y
                
                for i, child in enumerate(node["children"]):
                    child_y = child_y_start + (i * y_spacing)
                    position_node(child, child_x, child_y, level + 1)
        
        if self.folder_tree:
            position_node(self.folder_tree, x_start, y_start)
    
    def update_ants(self):
        """Update ant locations from logs"""
        for root, dirs, files in os.walk(self.root_path):
            for file in files:
                if file.endswith("_log.jsonl"):
                    ant_id = file.replace("_log.jsonl", "")
                    log_file = os.path.join(root, file)
                    
                    try:
                        with open(log_file, "r", encoding="utf-8") as f:
                            lines = f.readlines()
                            if lines:
                                last_entry = json.loads(lines[-1].strip())
                                location = last_entry.get("location", root)
                                state = last_entry.get("state", "unknown")
                                
                                self.ant_locations[ant_id] = location
                                self.ant_states[ant_id] = state
                                
                                if location not in self.ant_history[ant_id]:
                                    self.ant_history[ant_id].append(location)
                    except:
                        pass
    
    def draw_tree(self):
        """Draw the folder tree"""
        # Draw connections first
        for path, (x, y) in self.node_positions.items():
            # Find parent
            parent_path = os.path.dirname(path)
            if parent_path in self.node_positions and parent_path != path:
                px, py = self.node_positions[parent_path]
                pygame.draw.line(self.screen, (150, 150, 150), (px, py), (x, y), 2)
        
        # Draw nodes
        for path, (x, y) in self.node_positions.items():
            # Check if has ant
            has_ant = False
            ant_id = None
            ant_state = None
            
            for aid, location in self.ant_locations.items():
                if location == path:
                    has_ant = True
                    ant_id = aid
                    ant_state = self.ant_states.get(aid, "unknown")
                    break
            
            # Node color based on state
            if has_ant:
                if ant_state == "WORKING":
                    color = (255, 100, 100)  # Red - working
                elif ant_state in ["DYING", "DIED"]:
                    color = (150, 150, 150)  # Gray - dead
                else:
                    color = (100, 255, 100)  # Green - active
            else:
                color = (200, 200, 200)  # Gray - no ant
            
            # Draw node
            node_rect = pygame.Rect(x - 60, y - 20, 120, 40)
            pygame.draw.rect(self.screen, color, node_rect)
            pygame.draw.rect(self.screen, (0, 0, 0), node_rect, 2)
            
            # Folder name
            folder_name = os.path.basename(path) or "root"
            if len(folder_name) > 12:
                folder_name = folder_name[:9] + "..."
            
            text = self.font_small.render(folder_name, True, (0, 0, 0))
            self.screen.blit(text, (x - 55, y - 15))
            
            # Ant indicator
            if has_ant:
                ant_text = self.font_small.render(f"🐜 {ant_id[-6:]}", True, (0, 100, 0))
                self.screen.blit(ant_text, (x - 55, y + 5))
            
            # File count
            # Count files in this folder (simplified)
            try:
                files = [f for f in os.listdir(path) if os.path.isfile(os.path.join(path, f)) 
                        and not f.endswith("_log.jsonl") and not f.endswith("_territory.txt")]
                if files:
                    file_text = self.font_small.render(f"📄{len(files)}", True, (100, 100, 0))
                    self.screen.blit(file_text, (x + 50, y - 15))
            except:
                pass
    
    def draw_legend(self):
        """Draw legend"""
        y = 20
        x = self.width - 200
        
        legend_items = [
            ("🟢 Ant Active", (100, 255, 100)),
            ("🔴 Ant Working", (255, 100, 100)),
            ("⚪ Ant Dead", (150, 150, 150)),
            ("📁 Folder", (200, 200, 200)),
            ("📄 Files", (255, 255, 100)),
        ]
        
        for label, color in legend_items:
            pygame.draw.rect(self.screen, color, (x, y, 20, 20))
            text = self.font_small.render(label, True, (0, 0, 0))
            self.screen.blit(text, (x + 25, y))
            y += 25
    
    def draw_stats(self):
        """Draw statistics"""
        active_ants = len([a for a, s in self.ant_states.items() if s not in ["DIED", "DYING"]])
        total_ants = len(self.ant_locations)
        
        stats_text = [
            f"Total Ants: {total_ants}",
            f"Active Ants: {active_ants}",
            f"Folders: {len(self.node_positions)}",
            f"Time: {datetime.now().strftime('%H:%M:%S')}"
        ]
        
        y = 20
        for stat in stats_text:
            text = self.font_medium.render(stat, True, (0, 0, 0))
            self.screen.blit(text, (20, y))
            y += 30
    
    def run(self):
        """Main loop"""
        while self.running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        self.running = False
                    elif event.key == pygame.K_r:
                        self.build_tree()
                        self.calculate_positions()
            
            # Update
            self.update_ants()
            
            # Draw
            self.screen.fill((255, 255, 255))
            self.draw_tree()
            self.draw_legend()
            self.draw_stats()
            
            pygame.display.flip()
            self.clock.tick(2)  # 2 FPS (updates every 0.5 seconds)
        
        pygame.quit()

def main():
    import sys
    
    root_path = sys.argv[1] if len(sys.argv) > 1 else "test_environment"
    
    if not os.path.exists(root_path):
        print(f"ERROR: {root_path} not found!")
        print("Usage: python swarm_visualizer_pygame.py [path_to_test_environment]")
        return
    
    print("="*70)
    print("FUSION SWARM VISUALIZER (Pygame)")
    print("="*70)
    print(f"Monitoring: {os.path.abspath(root_path)}")
    print("Controls:")
    print("  R - Refresh tree")
    print("  ESC - Exit")
    print("="*70)
    
    try:
        visualizer = PygameSwarmVisualizer(root_path)
        visualizer.run()
    except ImportError:
        print("ERROR: Pygame not installed!")
        print("Install with: pip install pygame")
        print("\nOr use the tkinter version: python viewers/swarm_visualizer.py")

if __name__ == "__main__":
    main()

