#!/usr/bin/env python3
from flask import Flask, request, jsonify
import threading
import time
import requests

app = Flask(__name__)

# In-memory store
store = {}
versions = {}
lock = threading.Lock()

NODE_NAME = None
PEERS = []
GLOBAL_VERSION = 0
REQUEST_TIMEOUT = 3.0


def apply_put_local(key, value, version):
    with lock:
        cur_v = versions.get(key, 0)
        if version >= cur_v:
            store[key] = value
            versions[key] = version
            return True
        return False


@app.route("/get/<key>", methods=["GET"])
def get_key(key):
    with lock:
        val = store.get(key, None)
        v = versions.get(key, 0)
    return jsonify({"node": NODE_NAME, "key": key, "value": val, "version": v})


@app.route("/accept_put", methods=["POST"])
def accept_put():
    data = request.get_json(force=True)
    key = data["key"]
    value = data["value"]
    version = int(data["version"])
    apply_put_local(key, value, version)
    return jsonify({"accepted": True, "node": NODE_NAME, "key": key, "version": versions[key]})


@app.route("/eventual_put", methods=["POST"])
def eventual_put():
    global GLOBAL_VERSION
    data = request.get_json(force=True)
    key = data["key"]
    value = data["value"]
    delay = float(data.get("delay", 3.0))

    with lock:
        GLOBAL_VERSION += 1
        version = GLOBAL_VERSION

    apply_put_local(key, value, version)

    def propagate():
        time.sleep(delay)
        for peer in PEERS:
            try:
                requests.post(f"{peer}/accept_put",
                              json={"key": key, "value": value, "version": version},
                              timeout=REQUEST_TIMEOUT)
            except:
                pass
        print(f"[{NODE_NAME}] Propagated update for key={key}")

    threading.Thread(target=propagate, daemon=True).start()

    return jsonify({
        "result": "eventual_write_ok",
        "local_version": version,
        "propagate_after_sec": delay
    })


@app.route("/strong_put", methods=["POST"])
def strong_put():
    global GLOBAL_VERSION
    data = request.get_json(force=True)
    key = data["key"]
    value = data["value"]

    with lock:
        GLOBAL_VERSION += 1
        version = GLOBAL_VERSION

    apply_put_local(key, value, version)

    # Sync write
    for peer in PEERS:
        try:
            requests.post(f"{peer}/accept_put",
                          json={"key": key, "value": value, "version": version},
                          timeout=REQUEST_TIMEOUT)
        except Exception as e:
            return jsonify({"result": "failed", "peer_error": str(e)}), 500

    return jsonify({"result": "strong_write_ok", "version": version})


@app.route("/status", methods=["GET"])
def status():
    with lock:
        return jsonify({
            "node": NODE_NAME,
            "store": store,
            "versions": versions,
            "peers": PEERS
        })


if __name__ == "__main__":
    print("=== Distributed Key-Value Replica ===")
    PORT = int(input("Enter port number (e.g., 5000): "))
    NODE_NAME = input("Enter replica name (e.g., replica-0): ")

    p = input("Enter peers (comma-separated URLs) or leave empty: ")
    PEERS = [x.strip() for x in p.split(",") if x.strip()]

    print(f"\nStarting {NODE_NAME} on port {PORT}")
    print(f"Peers = {PEERS}")
    

    app.run(host="0.0.0.0", port=PORT, threaded=True)
