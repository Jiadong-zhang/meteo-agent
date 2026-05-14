import os
import signal
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PID_PATH = ROOT / "outputs" / "server.pid"
PORT = 8000


def pid_listening_on_port(port: int) -> int | None:
    if not sys.platform.startswith("win"):
        return None
    try:
        output = subprocess.check_output(["netstat", "-ano"], text=True, encoding="utf-8", errors="ignore")
    except Exception:
        return None
    for line in output.splitlines():
        if f":{port}" in line and "LISTENING" in line:
            parts = line.split()
            if parts and parts[-1].isdigit():
                return int(parts[-1])
    return None


def main() -> int:
    pid = None
    if PID_PATH.exists():
        pid = int(PID_PATH.read_text(encoding="utf-8").strip())
    else:
        pid = pid_listening_on_port(PORT)

    if not pid:
        print("No MeteoAgent server process found.")
        return 0

    try:
        os.kill(pid, signal.SIGTERM)
        print(f"Stopped MeteoAgent server process {pid}.")
    except ProcessLookupError:
        print(f"Process {pid} is not running.")
    finally:
        PID_PATH.unlink(missing_ok=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
