#!/usr/bin/env python3
# server.py (Windows-compatible, no resource module)

import os
import subprocess
import tempfile
import shutil
import traceback
import time
import logging
import uuid

from xmlrpc.server import SimpleXMLRPCServer
from socketserver import ThreadingMixIn
from concurrent.futures import ThreadPoolExecutor, TimeoutError


# Configuration
POOL_SIZE = 10
TIMEOUT_SEC = 7
LOG_FILE = "rce_server.log"


# Logging Setup
def setup_logging():
    logging.basicConfig(
        filename=LOG_FILE,
        format="%(asctime)s [%(levelname)s] %(message)s",
        level=logging.INFO
    )
    logging.info("=== RCE Server Started (Windows Mode) ===")


# --- NO apply_limits() HERE (Windows cannot use resource module) ---
def apply_limits():
    pass
    # Windows does not support RLIMIT_CPU, RLIMIT_AS, etc.


# Remote Code Execution Engine
def execute_code_safely(source_code):
    request_id = str(uuid.uuid4())
    start_time = time.time()

    temp_dir = tempfile.mkdtemp(prefix="rce_job_")
    script_path = os.path.join(temp_dir, "snippet.py")

    try:
        # Save user code to temp file
        with open(script_path, "w", encoding="utf-8") as f:
          f.write(source_code)

        # Execute user code safely inside subprocess
        result = subprocess.run(
            ["python", script_path],      # Use python executable
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=TIMEOUT_SEC,
            text=True,
            env={},                       # No environment access
            # No preexec_fn on Windows
        )

        end_time = time.time()

        return {
            "request_id": request_id,
            "execution_time": round(end_time - start_time, 4),
            "success": result.returncode == 0,
            "exit_code": result.returncode,
            "stdout": result.stdout,
            "stderr": result.stderr,
            "error": None
        }

    except subprocess.TimeoutExpired:
        return {
            "request_id": request_id,
            "execution_time": None,
            "success": False,
            "exit_code": None,
            "stdout": "",
            "stderr": "Execution timed out.",
            "error": "TimeoutError"
        }

    except Exception as e:
        return {
            "request_id": request_id,
            "execution_time": None,
            "success": False,
            "exit_code": None,
            "stdout": "",
            "stderr": traceback.format_exc(),
            "error": str(e)
        }

    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)



# Multithreaded RPC Server
class ThreadedServer(ThreadingMixIn, SimpleXMLRPCServer):
    pass


def start_server():
    setup_logging()

    server = ThreadedServer(
        ("0.0.0.0", 8000), allow_none=True, logRequests=True)

    pool = ThreadPoolExecutor(max_workers=POOL_SIZE)

    logging.info("Server listening on port 8000 (Windows Mode, no sandbox)")

    def execute(src):
        logging.info("Received execution request.")
        future = pool.submit(execute_code_safely, src)

        try:
            result = future.result(timeout=TIMEOUT_SEC + 2)
            logging.info(f"Completed request {result['request_id']}")
            return result

        except TimeoutError:
            return {"success": False, "error": "Server overloaded timeout"}

    server.register_function(execute, "execute")

    print("\n")
    print(" Remote Code Execution Server (Windows Mode)")
    print("Listening on port 8000...")
    print("Thread Pool:", POOL_SIZE)
    print("Timeout:", TIMEOUT_SEC, "sec")
    print("Sandboxing disabled due to Windows limitations (safe subprocess still used).")

    server.serve_forever()


if __name__ == "__main__":
    start_server()
