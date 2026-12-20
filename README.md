# Fusion Swarm

A distributed agent system where autonomous processes explore and cover a directory tree. One
ant starts — it spawns a child for every subdirectory, each of which does the same, until every
folder has exactly one ant standing in it. Then they all die.

Each ant is a real OS process (`subprocess.Popen`), and they never talk to each other directly —
the only coordination is a shared `ant_signals.txt` log. Before claiming a directory, an ant
checks that log to see if another ant already got there first, and skips it if so. That's the
whole protocol: spawn, claim territory, scan for unclaimed subfolders, fork off one child per
subfolder while keeping the last one for itself, process its own folder, then write a death
signal and exit. No shared memory, no locks, no central scheduler — just a log file that full
tree coverage happens to fall out of.

A small coordinator runs alongside the swarm watching that log: it can dispatch little "modules"
to an ant on request (find large files, detect duplicates, clean empty dirs, archive old files,
flatten deep nesting), and tracks/cleans up whatever gets deployed. Two visualizers can watch it
live — a Tkinter tree view, or a Pygame version with zoom and camera controls.

```bash
pip install pygame
python setup/fresh_test_setup.py      # generate a test directory tree
python tests/test_emergent_swarm.py   # run the swarm
python viewers/swarm_visualizer.py    # watch it live (run alongside)
```
