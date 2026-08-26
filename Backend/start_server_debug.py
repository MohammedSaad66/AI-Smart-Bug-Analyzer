import sys
import os
import traceback

log_file = open("server_debug.log", "w", encoding="utf-8")

class Logger:
    def __init__(self, stream, file):
        self.stream = stream
        self.file = file
    def write(self, data):
        self.stream.write(data)
        self.stream.flush()
        self.file.write(data)
        self.file.flush()
    def flush(self):
        self.stream.flush()
        self.file.flush()

sys.stdout = Logger(sys.stdout, log_file)
sys.stderr = Logger(sys.stderr, log_file)

print("Starting debug launcher...", flush=True)

try:
    print("Importing uvicorn and app...", flush=True)
    import uvicorn
    from app.main import app
    print("Imports successful! Starting Uvicorn server on http://127.0.0.1:8000...", flush=True)
    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="info")
except Exception as e:
    print("=== CRASH TRACEBACK ===", flush=True)
    traceback.print_exc(file=sys.stderr)
    sys.exit(1)
