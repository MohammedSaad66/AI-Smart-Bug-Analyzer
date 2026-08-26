import subprocess
import time
import urllib.request
import sys

print("Starting Uvicorn server startup benchmark...", flush=True)

start_time = time.perf_counter()

# Launch uvicorn app.main:app --port 8000
proc = subprocess.Popen(
    [sys.executable, "-m", "uvicorn", "app.main:app", "--port", "8000"],
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    text=True,
    bufsize=1
)

startup_complete_time = None

try:
    for line in proc.stdout:
        print(line, end="", flush=True)
        if "Application startup complete" in line:
            startup_complete_time = time.perf_counter()
            elapsed = startup_complete_time - start_time
            print(f"\n[BENCHMARK RESULT] Server startup complete in {elapsed:.3f} seconds!", flush=True)
            break
            
    if startup_complete_time is not None:
        # Test /docs HTTP endpoint immediately
        print("Testing HTTP GET http://127.0.0.1:8000/docs...", end="", flush=True)
        try:
            req = urllib.request.urlopen("http://127.0.0.1:8000/docs", timeout=5)
            print(f" SUCCESS (HTTP Status {req.status})", flush=True)
        except Exception as e:
            print(f" FAILED: {e}", flush=True)
            
        print("Testing HTTP GET http://127.0.0.1:8000/api/health...", end="", flush=True)
        try:
            req = urllib.request.urlopen("http://127.0.0.1:8000/api/health", timeout=5)
            print(f" SUCCESS (HTTP Status {req.status})", flush=True)
        except Exception as e:
            print(f" FAILED: {e}", flush=True)
            
finally:
    print("Shutting down benchmark server...", flush=True)
    proc.terminate()
    try:
        proc.wait(timeout=3)
    except subprocess.TimeoutExpired:
        proc.kill()
