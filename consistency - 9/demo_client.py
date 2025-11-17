#!/usr/bin/env python3
"""
demo_client.py

Runs a sequence to demonstrate:
1) Initialize key 'x' to 'init' using strong put (so all replicas start same)
2) Show eventual consistency: write to replica-0 only via /eventual_put (delay),
   read from all replicas immediately (divergence), wait until propagation completes,
   then read again (convergence).
3) Show strong consistency: do a /strong_put via replica-1 and show all replicas updated immediately.

Usage:
  python demo_client.py
"""

import requests
import time
import json

REPLICAS = [
    "http://localhost:5000",
    "http://localhost:5001",
    "http://localhost:5002",
]


def get(replica, key):
    resp = requests.get(f"{replica}/get/{key}", timeout=3)
    return resp.json()


def status_all(key):
    for r in REPLICAS:
        try:
            data = get(r, key)
            print(f"{r} -> value={data['value']} version={data['version']}")
        except Exception as e:
            print(f"{r} -> ERROR: {e}")
    print("-" * 60)


def strong_put(coord, key, value):
    resp = requests.post(f"{coord}/strong_put",
                         json={"key": key, "value": value}, timeout=5)
    return resp


def eventual_put(target, key, value, delay=4):
    resp = requests.post(f"{target}/eventual_put", json={"key": key,
                         "value": value, "delay": delay}, timeout=5)
    return resp


if __name__ == "__main__":
    key = "x"
    print("1) Initialize key 'x' to 'init' using strong_put on replica-0")
    r = strong_put(REPLICAS[0], key, "init")
    print("Coordinator response:", r.status_code, r.text)
    status_all(key)

    print("\n2) EVENTUAL CONSISTENCY demo")
    print(" -> Do eventual_put on replica-0 with delay=5s (writes locally then propagates after delay).")
    r = eventual_put(REPLICAS[0], key, "A", delay=5)
    print("eventual_put response:", r.status_code, r.text)

    print("\nImmediately after eventual_put (before propagation):")
    status_all(key)

    print("Wait 2 seconds (still before propagation)...")
    time.sleep(2)
    status_all(key)

    print("Wait another 4 seconds (after propagation should have occurred)...")
    time.sleep(4)
    status_all(key)

    print("\n3) STRONG CONSISTENCY demo")
    print(" -> Perform strong_put on replica-1 to set 'x' -> 'B' (synchronous to all).")
    r = strong_put(REPLICAS[1], key, "B")
    print("strong_put response:", r.status_code, r.text)
    status_all(key)

    print("\nDemo complete.")


# step 1:


# sudo apt update
# sudo apt upgrade -y

# step2:
# sudo apt install -y python3 python3-pip

# step 3:

# pip3 install flask requests

# step 4 :
# go to project(right click open terminal)
# cd /path/to/your/project


# step 5:
# Terminal 1 → Start Replica 0

# python3 replica.py --port 5000 --name replica-0 --peers http://localhost:5001,http://localhost:5002

# Terminal 2 → Start Replica 1
# python3 replica.py --port 5001 --name replica-1 --peers http://localhost:5000,http://localhost:5002

# Terminal 3 → Start Replica 2
# python3 replica.py --port 5002 --name replica-2 --peers http://localhost:5000,http://localhost:5001


# step 6:

# python3 demo_client.py

# step 7:

# optional:

# curl --version:(check if installed)
# sudo apt install curl -y

# to check values :

# curl http://localhost:5000/get/x
# curl http://localhost:5001/get/x
# curl http://localhost:5002/get/x
