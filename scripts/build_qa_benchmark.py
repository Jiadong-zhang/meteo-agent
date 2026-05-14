import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from meteo_agent.forum import main_build_qa


if __name__ == "__main__":
    main_build_qa()

