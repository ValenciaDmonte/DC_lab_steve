#!/usr/bin/env python3
# server.py
# Distributed server with Lamport logical clocks

import socket
import json
import time
import random
import threading
from datetime import datetime, timedelta
import argparse


def iso(t):
    return t.isoformat() + "Z"


class Server:
    def __init__(self, server_id, host, port, skew, peers):
        self.id = server_id
        self.host = host
        self.port = port
        self.skew = skew
        self.peers = peers
        self.lamport = 0
        self.sock = None
        self.lock = threading.Lock()

    def local_time(self):
        return iso(datetime.utcnow() + timedelta(seconds=self.skew))

    def inc(self):
        with self.lock:
            self.lamport += 1
            return self.lamport

    def connect(self):
        self.sock = socket.socket()
        self.sock.connect((self.host, self.port))

        reg = {"type": "register", "server_id": self.id}
        self.send(reg)

        threading.Thread(target=self.listen, daemon=True).start()

    def send(self, obj):
        self.sock.sendall((json.dumps(obj)+"\n").encode())

    def listen(self):
        f = self.sock.makefile("r")
        for line in f:
            if not line.strip():
                continue
            msg = json.loads(line.strip())

            if msg["type"] == "relay":
                incoming_lam = msg["lamport"]

                with self.lock:
                    self.lamport = max(self.lamport, incoming_lam) + 1

                self.log(f"RECEIVED FROM {msg['from']}: {msg['payload']}")

    def log(self, message):
        lam = self.inc()
        self.send({
            "type": "log",
            "server_id": self.id,
            "lamport": lam,
            "local_ts": self.local_time(),
            "msg": message
        })

    def send_to(self, target, payload):
        lam = self.inc()

        # **Log send event**
        self.log(f"SENT TO {target}: {payload}")

        # Actual message to target server
        self.send({
            "type": "send_to",
            "server_id": self.id,
            "lamport": lam,
            "target": target,
            "payload": payload
        })

    def run(self):
        while True:
            # internal event
            self.log(f"Internal event at {self.id}")

            # random send event
            if self.peers and random.random() < 0.4:
                tgt = random.choice(self.peers)
                self.send_to(tgt, f"PING from {self.id}")

            time.sleep(random.uniform(1, 3))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--id", type=int, required=True)
    ap.add_argument("--host", default="localhost")
    ap.add_argument("--port", default=9000, type=int)
    ap.add_argument("--skew", type=float, default=0.0)
    ap.add_argument("--peers", default="")
    args = ap.parse_args()

    peers = [int(x) for x in args.peers.split(",") if x]

    srv = Server(args.id, args.host, args.port, args.skew, peers)
    srv.connect()
    srv.run()
