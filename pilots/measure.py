"""Sample peak memory and CPU use of a pilot render and its subprocesses."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import time

import psutil


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    command = args.command[1:] if args.command and args.command[0] == "--" else args.command
    if not command:
        parser.error("Pass a command after the report path.")
    args.report.parent.mkdir(parents=True, exist_ok=True)
    log = args.report.with_suffix(".log")
    started = time.perf_counter()
    peaks, cpu = 0, {}
    with log.open("w", encoding="utf-8") as output:
        proc = subprocess.Popen(command, stdout=output, stderr=subprocess.STDOUT,
                                env={**os.environ, "PYTHONUNBUFFERED": "1", "PYTHONIOENCODING": "utf-8",
                                     "OMP_NUM_THREADS": "4"})
        root = psutil.Process(proc.pid)
        while proc.poll() is None:
            rss = 0
            try:
                members = [root, *root.children(recursive=True)]
            except psutil.NoSuchProcess:
                break
            for member in members:
                try:
                    rss += member.memory_info().rss
                    times = member.cpu_times()
                    cpu[member.pid] = times.user + times.system
                except psutil.NoSuchProcess:
                    continue
            peaks = max(peaks, rss)
            time.sleep(0.35)
        proc.wait()
    seconds = time.perf_counter() - started
    report = dict(exit_code=proc.returncode, wall_seconds=round(seconds, 2), sample_interval_seconds=0.35,
                  sampled_peak_tree_mib=round(peaks / 1024**2, 1), sampled_cpu_seconds=round(sum(cpu.values()), 2),
                  sampled_mean_cpu_cores=round(sum(cpu.values()) / seconds, 2))
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report))
    if proc.returncode:
        print(log.read_text(encoding="utf-8", errors="replace"))
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
