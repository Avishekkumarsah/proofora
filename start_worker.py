"""
Convenience launcher for VERITY Background Worker.
Can be executed from root:
    python start_worker.py
"""
import sys
import os

backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "backend"))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

os.environ["PYTHONPATH"] = backend_dir + os.pathsep + os.environ.get("PYTHONPATH", "")

from app.workers.runner import run_worker_loop

if __name__ == "__main__":
    print(f"\n[VERITY] Starting Background Worker Loop (Media Forensics & Tasks) ...")
    run_worker_loop()

