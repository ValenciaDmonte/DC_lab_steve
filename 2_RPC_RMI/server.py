#!/usr/bin/env python3
# server.py

import os
import subprocess
import tempfile
import shutil
import traceback
import time
import logging
import uuid
import resource

from xmlrpc.server import SimpleXMLRPCServer
from socketserver import ThreadingMixIn
from concurrent.futures import ThreadPoolExecutor, TimeoutError

# ================================
# Configuration
# ================================
POOL_SIZE = 10
TIMEOUT_SEC = 7
MEMORY_LIMIT_MB = 256
LOG_FILE = "rce_server.log"


# ================================
# Logging Setup
# ================================
def setup_logging():
    logging.basicConfig(
        filename=LOG_FILE,
        format="%(asctime)s [%(levelname)s] %(message)s",
        level=logging.INFO
    )
    logging.info("=== RCE Server Started ===")


# ================================
# Resource Limits for Sandboxed Execution
# ================================
def apply_limits():
    resource.setrlimit(resource.RLIMIT_CPU, (TIMEOUT_SEC + 1, TIMEOUT_SEC + 1))
    mem_bytes = MEMORY_LIMIT_MB * 1024 * 1024
    resource.setrlimit(resource.RLIMIT_AS, (mem_bytes, mem_bytes))
    resource.setrlimit(resource.RLIMIT_NOFILE, (16, 16))


# ================================
# Remote Code Execution Engine
# ================================
def execute_code_safely(source_code):
    request_id = str(uuid.uuid4())
    start_time = time.time()

    temp_dir = tempfile.mkdtemp(prefix="rce_job_")
    script_path = os.path.join(temp_dir, "snippet.py")

    try:
        # Save user code
        with open(script_path, "w") as f:
            f.write(source_code)

        # Execute inside sandboxed process
        result = subprocess.run(
            ["python3", script_path],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=TIMEOUT_SEC,
            text=True,
            env={},            # no environment access
            preexec_fn=apply_limits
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


# ================================
# Multithreaded RPC Server
# ================================
class ThreadedServer(ThreadingMixIn, SimpleXMLRPCServer):
    pass


def start_server():
    setup_logging()

    server = ThreadedServer(
        ("0.0.0.0", 8000), allow_none=True, logRequests=True)
    pool = ThreadPoolExecutor(max_workers=POOL_SIZE)

    logging.info("Server listening on port 8000")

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

    print("\n===============================")
    print(" Remote Code Execution Server ")
    print("===============================")
    print("Listening on port 8000...")
    print("Thread Pool:", POOL_SIZE)
    print("Timeout:", TIMEOUT_SEC, "sec")

    server.serve_forever()


if __name__ == "__main__":
    start_server()
