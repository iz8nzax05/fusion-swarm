"""
Live Swarm Viewer

Shows current ant markers, ant files, factory directories, and recent signals.
"""
import os
import time
import argparse
from collections import defaultdict


def collect_ant_markers(base_path="."):
    markers = []
    for root, dirs, files in os.walk(base_path):
        for file in files:
            if file.endswith("_marker.txt") and file.startswith("ANT_"):
                markers.append(os.path.join(root, file))
    return markers


def collect_ant_files(base_path="."):
    ant_files = []
    for root, dirs, files in os.walk(base_path):
        for file in files:
            if file.startswith("ANT_") and file.endswith(".py"):
                ant_files.append(os.path.join(root, file))
    return ant_files


def collect_factories(base_path="."):
    factories = []
    for root, dirs, files in os.walk(base_path):
        for dir_name in dirs:
            if dir_name.startswith("factory_"):
                factories.append(os.path.join(root, dir_name))
    return factories


def tail_signal_file(signal_file, max_lines=10):
    if not os.path.exists(signal_file):
        return []
    with open(signal_file, "r", encoding="utf-8") as handle:
        lines = handle.readlines()
    return lines[-max_lines:]


def format_section(title, entries):
    print(f"\n=== {title} ({len(entries)}) ===")
    if not entries:
        print("  (none)")
    else:
        for entry in entries:
            print(f"  - {entry}")


def summarize_markers(markers):
    summary = defaultdict(list)
    for marker in markers:
        parts = marker.split(os.sep)
        ant_id = os.path.basename(marker).replace("_marker.txt", "")
        summary[ant_id].append(os.path.dirname(marker))
    return summary


def main():
    parser = argparse.ArgumentParser(description="Live swarm viewer")
    parser.add_argument("--interval", type=float, default=2.0, help="Refresh interval seconds")
    parser.add_argument("--signals", default="ant_signals.txt", help="Signal file path")
    args = parser.parse_args()

    try:
        while True:
            os.system("cls" if os.name == "nt" else "clear")
            print("Fusion Swarm - Live Viewer")
            print("=" * 50)
            print(time.strftime("%Y-%m-%d %H:%M:%S"))

            markers = collect_ant_markers("test_environment")
            ant_files = collect_ant_files("test_environment")
            factories = collect_factories("test_environment")
            signals = tail_signal_file(args.signals)

            marker_summary = summarize_markers(markers)
            print(f"\nActive Ant Markers ({len(marker_summary)} ants)")
            if not marker_summary:
                print("  (none)")
            else:
                for ant_id, locations in marker_summary.items():
                    print(f"  {ant_id}:")
                    for loc in locations:
                        print(f"    • {loc}")

            format_section("Ant Files (awaiting cleanup)", ant_files)
            format_section("Factories", factories)

            print(f"\nRecent Signals (last {len(signals)} entries)")
            if not signals:
                print("  (none)")
            else:
                for line in signals:
                    print(f"  {line.strip()}")

            print("\nPress Ctrl+C to exit viewer.")
            time.sleep(args.interval)

    except KeyboardInterrupt:
        print("\nViewer stopped.")


if __name__ == "__main__":
    main()

