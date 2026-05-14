import socket
import subprocess
import sys
import time
from pathlib import Path
from urllib.request import urlopen


ROOT = Path(__file__).resolve().parents[1]
OUTPUTS = ROOT / "outputs"
HOST = "127.0.0.1"
PORT = 8000
URL = f"http://{HOST}:{PORT}"


def port_is_open(host: str, port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.5)
        return sock.connect_ex((host, port)) == 0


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


def wait_until_ready(timeout_seconds: float = 15.0) -> bool:
    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        try:
            with urlopen(f"{URL}/api/health", timeout=1.0) as response:
                return response.status == 200
        except Exception:
            time.sleep(0.4)
    return False


def tail(path: Path, max_chars: int = 2000) -> str:
    if not path.exists():
        return ""
    text = path.read_text(encoding="utf-8", errors="ignore")
    return text[-max_chars:]


def main() -> int:
    OUTPUTS.mkdir(parents=True, exist_ok=True)
    if port_is_open(HOST, PORT):
        pid = pid_listening_on_port(PORT)
        if pid:
            (OUTPUTS / "server.pid").write_text(str(pid), encoding="utf-8")
        print(f"MeteoAgent already appears to be running: {URL}")
        if pid:
            print(f"PID: {pid}")
        return 0

    stdout_path = OUTPUTS / "server.log"
    stderr_path = OUTPUTS / "server.err.log"
    stdout_file = stdout_path.open("ab", buffering=0)
    stderr_file = stderr_path.open("ab", buffering=0)

    creationflags = 0
    if sys.platform.startswith("win"):
        creationflags |= getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)

    process = subprocess.Popen(
        [sys.executable, str(ROOT / "scripts" / "run_server.py")],
        cwd=ROOT,
        stdout=stdout_file,
        stderr=stderr_file,
        stdin=subprocess.DEVNULL,
        close_fds=True,
        creationflags=creationflags,
    )
    (OUTPUTS / "server.pid").write_text(str(process.pid), encoding="utf-8")

    if wait_until_ready():
        print(f"MeteoAgent is running: {URL}")
        print(f"PID: {process.pid}")
        print(f"Logs: {stdout_path}")
        return 0

    print("Server did not become ready within 15 seconds.")
    print(f"PID: {process.pid}")
    print(f"stderr tail:\n{tail(stderr_path)}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
