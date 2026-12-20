# Fusion Swarm

A distributed agent system where autonomous processes explore and cover a directory tree. One
ant starts. It spawns a child for every subdirectory it finds, each child does the same thing,
and this keeps going until every folder has exactly one ant standing in it. Then they all die.

Each ant is a real OS process, spawned with `subprocess.Popen`, and they never talk to each other
directly. The only coordination is a shared `ant_signals.txt` log. Before claiming a directory, an
ant checks that log to see if another ant already got there first, and skips it if so. That's the
whole protocol: spawn, claim territory, scan for unclaimed subfolders, fork off one child per
subfolder while keeping the last one for itself, process its own folder, then write a death signal
and exit. No shared memory, no locks, no central scheduler. Full tree coverage just falls out of a
log file.

A small coordinator runs alongside the swarm, watching that same log. It can dispatch little
"modules" to an ant on request, things like finding large files, detecting duplicates, cleaning
empty folders, archiving old files, or flattening deeply nested ones, and it tracks and cleans up
whatever gets deployed. Two visualizers can watch the whole thing live, a Tkinter tree view and a
Pygame version with zoom and camera controls.

```bash
pip install pygame
python setup/fresh_test_setup.py      # generate a test directory tree
python tests/test_emergent_swarm.py   # run the swarm
python viewers/swarm_visualizer.py    # watch it live (run alongside)
```
