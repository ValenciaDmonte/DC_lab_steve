#!/usr/bin/env python3
"""
replica.py

Run:
  python replica.py --port 5000 --name replica-0 --peers http://localhost:5001,http://localhost:5002

Endpoints:
- GET  /get/<key>
- POST /eventual_put  (json: {"key":"k","value":"v","delay":seconds})
- POST /strong_put    (json: {"key":"k","value":"v"})
- POST /accept_put    (json: {"key":"k","value":"v","version":n})
- GET  /status

This is a simple educational server demonstrating:
- eventual consistency via delayed async propagation
- strong consistency via synchronous replication to all peers
"""

from flask import Flask, request, jsonify
import argparse
import threading
import time
import requests

app = Flask(__name__)

# In-memory store and versions
store = {}
versions = {}
lock = threading.Lock()

NODE_NAME = None
PEERS = []           # list of peer base URLs
GLOBAL_VERSION = 0   # local monotonic version counter used by coordinator
REQUEST_TIMEOUT = 3.0


def apply_put_local(key, value, version):
    """Apply a write locally using Last-Writer-Wins by version number."""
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
        v = versions.get(key, 0)
        val = store.get(key, None)
    return jsonify({"node": NODE_NAME, "key": key, "value": val, "version": v}), 200


@app.route("/status", methods=["GET"])
def status():
    with lock:
        s = dict(store)
        vs = dict(versions)
    return jsonify({"node": NODE_NAME, "store": s, "versions": vs, "peers": PEERS}), 200


@app.route("/accept_put", methods=["POST"])
def accept_put():
    """
    Peers call this to apply a write:
    Body: {"key":"k","value":"v","version":n}
    """
    data = request.get_json(force=True)
    key = data["key"]
    value = data["value"]
    version = int(data["version"])
    accepted = apply_put_local(key, value, version)
    with lock:
        cur_version = versions.get(key, 0)
    return jsonify({"accepted": accepted, "node": NODE_NAME, "key": key, "version": cur_version}), 200


@app.route("/eventual_put", methods=["POST"])
def eventual_put():
    """
    Async (eventual) write:
    Body: {"key":"k","value":"v","delay": seconds (optional)}
    Behavior:
     - increment local GLOBAL_VERSION
     - write locally
     - spawn background thread to propagate after delay to peers
    """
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
                              json={"key": key, "value": value,
                                    "version": version},
                              timeout=REQUEST_TIMEOUT)
            except Exception as e:
                print(f"[{NODE_NAME}] Eventual propagate -> failed to {peer}: {e}")
        print(f"[{NODE_NAME}] Eventual propagation complete for {key} v={version}")

    t = threading.Thread(target=propagate, daemon=True)
    t.start()

    return jsonify({"result": "written_locally", "node": NODE_NAME, "key": key,
                    "version": version, "propagate_after_s": delay, "peers": PEERS}), 200


@app.route("/strong_put", methods=["POST"])
def strong_put():
    """
    Strong write (synchronous replication):
    Body: {"key":"k","value":"v"}
    Behavior:
      - increment GLOBAL_VERSION
      - apply to self
      - synchronously send accept_put to all peers
      - if any peer fails -> return error (no commit)
    """
    global GLOBAL_VERSION
    data = request.get_json(force=True)
    key = data["key"]
    value = data["value"]

    with lock:
        GLOBAL_VERSION += 1
        version = GLOBAL_VERSION

    # apply locally
    apply_put_local(key, value, version)

    errors = []
    for peer in PEERS:
        try:
            resp = requests.post(f"{peer}/accept_put",
                                 json={"key": key, "value": value,
                                       "version": version},
                                 timeout=REQUEST_TIMEOUT)
            if resp.status_code != 200:
                errors.append((peer, resp.status_code))
        except Exception as e:
            errors.append((peer, str(e)))

    if errors:
        return jsonify({"result": "failed", "reason": "peer_errors", "errors": errors}), 500

    return jsonify({"result": "committed", "node": NODE_NAME, "key": key, "version": version}), 200


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--name", type=str, required=True)
    parser.add_argument("--peers", type=str, default="")
    parser.add_argument("--timeout", type=float, default=3.0)
    args = parser.parse_args()

    NODE_NAME = args.name
    REQUEST_TIMEOUT = args.timeout
    if args.peers.strip():
        PEERS = [p.strip().rstrip("/")
                 for p in args.peers.split(",") if p.strip()]

    print(f"Starting node {NODE_NAME} on port {args.port}, peers={PEERS}")
    app.run(host="0.0.0.0", port=args.port, threaded=True)
