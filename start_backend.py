"""
Convenience launcher for VERITY FastAPI Backend.
Can be executed from anywhere:
    python start_backend.py
"""
import sys
import os
import warnings

# Suppress harmless urllib3/chardet mismatch warnings from requests
warnings.filterwarnings("ignore", message="urllib3.*or chardet.*doesn't match a supported version")

# Ensure backend directory is in sys.path
backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "backend"))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

os.environ["PYTHONPATH"] = backend_dir + os.pathsep + os.environ.get("PYTHONPATH", "")

if __name__ == "__main__":
    import uvicorn
    print(f"\n[VERITY] Starting FastAPI Backend on http://127.0.0.1:8000 ...")
    print(f"[VERITY] Swagger API Docs at: http://127.0.0.1:8000/docs\n")
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True, app_dir=backend_dir)

