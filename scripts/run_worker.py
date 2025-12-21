import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT_DIR))

from app.worker.worker import run_worker

if __name__ == "__main__":
    run_worker()
