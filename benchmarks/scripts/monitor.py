"""
Memory pressure watcher. Run alongside `bench measure` in a separate terminal.
Polls vm_stat every N seconds and logs a line only when swap activity crosses
a threshold, including the running java process's command line.

Usage:
    python monitor.py [--interval 10] [--threshold 100] [--log results/memory_watch.log]
"""
import argparse
import datetime as dt
import subprocess
import sys
import time
from pathlib import Path


def vm_stat_counters() -> dict[str, int]:
    out = subprocess.run(["vm_stat"], capture_output=True, text=True, check=True).stdout
    c: dict[str, int] = {}
    for line in out.splitlines():
        if ":" in line:
            k, _, v = line.partition(":")
            try:
                c[k.strip()] = int(v.strip().rstrip("."))
            except ValueError:
                pass
    return c


def java_process() -> tuple[int, str] | None:
    out = subprocess.run(["ps", "-eo", "pid,command"], capture_output=True, text=True, check=True).stdout
    for line in out.splitlines():
        parts = line.strip().split(None, 1)
        if len(parts) == 2 and "java" in parts[1] and "grep" not in parts[1]:
            try:
                return int(parts[0]), parts[1]
            except ValueError:
                continue
    return None


def rss_mb(pid: int) -> int | None:
    try:
        out = subprocess.run(["ps", "-p", str(pid), "-o", "rss="], capture_output=True, text=True, check=True).stdout.strip()
        return int(out) // 1024
    except Exception:
        return None


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--interval", type=int, default=10)
    parser.add_argument("--threshold", type=int, default=100,
                        help="pages (16 KB each) per interval of swap I/O before flagging")
    parser.add_argument("--log", default="results/memory_watch.log")
    args = parser.parse_args()

    log_path = Path(args.log)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log = log_path.open("a", buffering=1)

    def emit(msg: str) -> None:
        stamp = dt.datetime.now().isoformat(timespec="seconds")
        line = f"{stamp}  {msg}"
        print(line)
        log.write(line + "\n")

    emit(f"watcher started. interval={args.interval}s threshold={args.threshold} pages ({args.threshold*16} KB)")

    prev = vm_stat_counters()
    while True:
        time.sleep(args.interval)
        cur = vm_stat_counters()
        d_out = cur.get("Swapouts", 0) - prev.get("Swapouts", 0)
        d_in = cur.get("Swapins", 0) - prev.get("Swapins", 0)
        free_mb = cur.get("Pages free", 0) * 16 // 1024
        prev = cur
        if d_out >= args.threshold or d_in >= args.threshold:
            java = java_process()
            if java:
                pid, cmd = java
                emit(
                    f"SWAP: +{d_out} out, +{d_in} in in last {args.interval}s; "
                    f"free={free_mb} MB; java pid={pid} rss={rss_mb(pid)} MB"
                )
                emit(f"  cmd: {cmd}")
            else:
                emit(
                    f"SWAP: +{d_out} out, +{d_in} in in last {args.interval}s; "
                    f"free={free_mb} MB; no java process running"
                )


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(0)