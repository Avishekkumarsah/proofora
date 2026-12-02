"""
Direct launcher from within the backend directory:
    python run.py
"""
import sys
import os

cur_dir = os.path.dirname(os.path.abspath(__file__))
if cur_dir not in sys.path:
    sys.path.insert(0, cur_dir)

# Crucial for Windows multiprocessing: child spawn processes inherit PYTHONPATH
os.environ["PYTHONPATH"] = cur_dir + os.pathsep + os.environ.get("PYTHONPATH", "")

if __name__ == "__main__":
    import uvicorn
    print(f"\n[VERITY] Starting FastAPI Backend on http://127.0.0.1:8000 ...")
    print(f"[VERITY] Swagger API Docs at: http://127.0.0.1:8000/docs\n")
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True, app_dir=cur_dir)
