import time

def test_import(mod_name):
    t0 = time.time()
    print(f"Importing {mod_name}...", end="", flush=True)
    try:
        __import__(mod_name)
        print(f" SUCCESS ({time.time()-t0:.2f}s)", flush=True)
    except Exception as e:
        print(f" FAILED: {e}", flush=True)

test_import("fastapi")
test_import("uvicorn")
test_import("app.config")
test_import("app.schemas.bug_schema")
test_import("app.services.cleaner")
test_import("app.services.chunker")
test_import("app.services.embedder")
test_import("app.services.vector_store")
test_import("app.services.dataset_loader")
test_import("app.services.agent_orchestrator")
test_import("app.api.routes")
test_import("app.main")
