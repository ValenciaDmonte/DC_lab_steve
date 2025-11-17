#!/usr/bin/env python3
# API Key Manager using Multi-threading (Final Clean Version)

import threading
import uuid
import time
from datetime import datetime, timedelta
from flask import Flask, request, jsonify

app = Flask(__name__)

# ---------------- CONFIG ----------------
KEY_LIFETIME = timedelta(minutes=5)      # Delete key if no keepalive for 5 min
# Auto-release blocked key after 60 sec
BLOCK_TIMEOUT = timedelta(seconds=60)
SWEEP_INTERVAL = 5                       # Background checker runs every 5 sec

# ---------------- STORAGE ----------------
keys = {}       # { key: {status, created_at, last_keepalive, blocked_at} }
lock = threading.Lock()


def now():
    return datetime.utcnow()


def iso(t):
    return t.isoformat() + "Z"

# ---------------- KEY FUNCTIONS ----------------


def create_key():
    k = str(uuid.uuid4())
    t = now()
    entry = {
        "key": k,
        "status": "available",
        "created_at": t,
        "last_keepalive": t,
        "blocked_at": None
    }
    with lock:
        keys[k] = entry
    return entry


def get_key():
    with lock:
        for k, entry in keys.items():
            if entry["status"] == "available":
                entry["status"] = "blocked"
                entry["blocked_at"] = now()
                return entry
    return None


def keep_alive(k):
    with lock:
        if k not in keys:
            return None, "not_found"
        entry = keys[k]
        entry["last_keepalive"] = now()
        return entry, "ok"


def unblock_key(k):
    with lock:
        if k not in keys:
            return None, "not_found"
        entry = keys[k]
        entry["status"] = "available"
        entry["blocked_at"] = None
        return entry, "done"

# ---------------- BACKGROUND SWEEPER ----------------


def sweeper(stop_event):
    while not stop_event.is_set():
        t = now()
        with lock:
            to_delete = []
            for k, e in list(keys.items()):

                # 1. Expire key if no keepalive within 5 min
                if t - e["last_keepalive"] > KEY_LIFETIME:
                    to_delete.append(k)
                    continue

                # 2. Auto-release blocked keys after 60 sec
                if e["status"] == "blocked" and e["blocked_at"]:
                    if t - e["blocked_at"] > BLOCK_TIMEOUT:
                        e["status"] = "available"
                        e["blocked_at"] = None

        # Delete expired keys
        with lock:
            for k in to_delete:
                del keys[k]

        stop_event.wait(SWEEP_INTERVAL)


stop_event = threading.Event()
threading.Thread(target=sweeper, args=(stop_event,), daemon=True).start()

# ---------------- ENDPOINTS ----------------


@app.route("/create", methods=["POST"])
def http_create():
    e = create_key()
    return jsonify({
        "key": e["key"],
        "status": "available",
        "expires_at": iso(e["last_keepalive"] + KEY_LIFETIME)
    }), 201


@app.route("/get", methods=["GET"])
def http_get():
    e = get_key()
    if not e:
        return jsonify({"error": "no_available_keys"}), 404
    return jsonify({
        "key": e["key"],
        "status": "blocked",
        "blocked_at": iso(e["blocked_at"]),
        "next_auto_release": iso(e["blocked_at"] + BLOCK_TIMEOUT)
    })


@app.route("/keepalive", methods=["POST"])
def http_keepalive():
    data = request.get_json() or {}
    k = data.get("key")
    if not k:
        return jsonify({"error": "missing_key"}), 400
    e, msg = keep_alive(k)
    if msg == "not_found":
        return jsonify({"error": "key_not_found"}), 404
    return jsonify({
        "message": "keepalive_received",
        "key": k,
        "next_expiry": iso(e["last_keepalive"] + KEY_LIFETIME)
    })


@app.route("/unblock", methods=["POST"])
def http_unblock():
    data = request.get_json() or {}
    k = data.get("key")
    if not k:
        return jsonify({"error": "missing_key"}), 400
    e, msg = unblock_key(k)
    if msg == "not_found":
        return jsonify({"error": "key_not_found"}), 404
    return jsonify({"message": "unblocked", "key": k})


@app.route("/list")
def http_list():
    with lock:
        return jsonify(keys)


# ---------------- MAIN ----------------
if __name__ == "__main__":
    print("Server started on http://0.0.0.0:5000")
    app.run(host="0.0.0.0", port=5000, threaded=True)


# sudo apt update

# python3 --version
# pip3 --version

# sudo apt install python3-pip -y

# pip3 install Flask

# mkdir api_key_manager
# cd api_key_manager

# python3 api_key_server.py


# create key :

# curl -X POST http://127.0.0.1:5000/create

# get key :

# curl http://127.0.0.1:5000/get

# send keep alive :

# curl -X POST -H "Content-Type: application/json" \
# -d '{"key":"KEY_HERE"}' \
# http://127.0.0.1:5000/keepalive

# unblock key :

# curl -X POST -H "Content-Type: application/json" \
# -d '{"key":"KEY_HERE"}' \
# http://127.0.0.1:5000/unblock


# check list :

# curl http://127.0.0.1:5000/list

# watch key status repeatedly every 5 seconds by this can check Check auto-release after 60 seconds andCheck expiration after 5 minutes :

# watch -n 5 "curl -s http://127.0.0.1:5000/list"
