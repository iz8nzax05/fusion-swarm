# Fusion Swarm

A distributed agent system where autonomous processes explore and cover a directory tree. One ant starts — it spawns children for every subdirectory, each of which does the same, until every folder has exactly one ant. Then they all die.

---

## How it works

Each ant is a real OS process, spawned via `subprocess.Popen`. They don't communicate directly — coordination happens through a shared `ant_signals.txt` signal log. Before claiming a directory, an ant reads the log to check if another ant is already there. If it is, it skips it. This is the only form of communication.

**Ant lifecycle:**
1. Spawn — write `ANT_SPAWNED` signal, claim territory
2. Assess — scan for unclaimed subdirectories
3. Divide — spawn one child process per unclaimed subdir, take the last one itself
4. Work — process files in the assigned folder
5. Die — write `ANT_DIED` signal, terminate

The result is complete tree coverage with no coordination system, no shared memory, no locks — just a log file.

---

## Core system

A three-part coordinator runs alongside the swarm:

- **SignalProcessor** — validates and routes incoming signals (JSON or colon-separated format)
- **ModuleDispatcher** — when an ant signals `REQUEST_MODULE`, dispatches one of 5 modules to that location: `find_large_files`, `detect_duplicates`, `clean_empty_dirs`, `archive_old_files`, `flatten_deep_nesting`
- **FactoryManager** — tracks deployed factories, auto-cleans expired ones

---

## Visualizers

Two real-time visualizers read `ant_signals.txt` and render the swarm live:

- **`swarm_visualizer.py`** — Tkinter tree view showing ant locations, states, and movement history
- **`swarm_visualizer_pygame.py`** — Pygame version with animations, zoom, and camera controls

---

## Running it

```bash
pip install pygame

# Generate test directory tree
python setup/fresh_test_setup.py

# Run the swarm
python tests/test_emergent_swarm.py

# Watch it in real-time (run alongside the swarm)
python viewers/swarm_visualizer.py
# or
python viewers/swarm_visualizer_pygame.py
```

---

## Structure

```
ants/
├── emergent_ant.py        # Ant agent: lifecycle, territory, signals (497 lines)
├── Make_ants_starter.py   # Swarm launcher (402 lines)
└── kill_ant.py            # Force-terminate ants (57 lines)

core/
├── core.py                # Main coordinator: signal monitor + factory manager (223 lines)
├── core_part1.py          # SignalProcessor: validate + route signals (133 lines)
├── core_part2.py          # ModuleDispatcher: deploy factory modules (182 lines)
└── core_part3.py          # FactoryManager: track + cleanup factories (190 lines)

viewers/
├── swarm_visualizer.py         # Tkinter live tree view (653 lines)
├── swarm_visualizer_pygame.py  # Pygame animated visualizer (294 lines)
├── view_ant_logs.py            # Log reader (177 lines)
└── view_emergent_results.py    # Results summary (150 lines)

setup/
└── fresh_test_setup.py    # Generates test directory tree (109 lines)

tests/                     # Test runners and demos
tools/                     # Coverage checker, cleanup, folder generator
```

**~4,700 lines total.**
