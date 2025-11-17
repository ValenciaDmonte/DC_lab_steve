#!/usr/bin/env python3
# manager.py
# Central Log Manager using Lamport clocks
import threading
import socket
import json
import time
import heapq
from datetime import datetime

HOST = "0.0.0.0"
PORT = 9000

clients = {}         # server_id -> (conn, addr)
clients_lock = threading.Lock()

logs = []            # heap of (lamport, server_id, seq, data)
logs_lock = threading.Lock()
seq = 0


def now():
    return datetime.utcnow().isoformat() + "Z"


def handle_client(conn, addr):
    global seq
    server_id = None
    try:
        f = conn.makefile("r")

        # First message must be registration
        reg = json.loads(f.readline().strip())
        server_id = int(reg["server_id"])
        print(f"[{now()}] Registered server {server_id}")

        with clients_lock:
            clients[server_id] = conn

        # Receive logs / relay requests
        for line in f:
            if not line.strip():
                continue
            msg = json.loads(line.strip())

            if msg["type"] == "log":
                lam = msg["lamport"]
                local_ts = msg["local_ts"]
                text = msg["msg"]

                with logs_lock:
                    seq += 1
                    heapq.heappush(logs, (lam, server_id, seq, {
                        "server_id": server_id,
                        "lamport": lam,
                        "local_ts": local_ts,
                        "recv_ts": now(),
                        "msg": text
                    }))

                conn.sendall((json.dumps({"type": "ack"})+"\n").encode())

            elif msg["type"] == "send_to":
                target = msg["target"]
                payload = msg["payload"]

                with clients_lock:
                    if target in clients:
                        relay = {
                            "type": "relay",
                            "from": server_id,
                            "lamport": msg["lamport"],
                            "payload": payload
                        }
                        clients[target].sendall(
                            (json.dumps(relay)+"\n").encode())
    except Exception as e:
        print("ERR:", e)
    finally:
        with clients_lock:
            if server_id in clients:
                del clients[server_id]
        print(f"[{now()}] Server {server_id} disconnected")


def dump_logs():
    while True:
        time.sleep(4)
        with logs_lock:
            sorted_logs = sorted(logs, key=lambda x: (x[0], x[1], x[2]))

        if not sorted_logs:
            continue

        print("="*90)
        print(f"[{now()}] MERGED LOGS")
        print(f"{'Lamport':>7} | {'Srv':>3} | {'Local Time':25} | {'Message'}")
        print("-"*90)

        for lam, srv, _, d in sorted_logs:
            print(f"{lam:7} | {srv:3} | {d['local_ts'][:25]:25} | {d['msg']}")

        print("="*90)


def main():
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind((HOST, PORT))
    s.listen(10)

    print(f"[{now()}] Log Manager running on port {PORT}")

    threading.Thread(target=dump_logs, daemon=True).start()

    while True:
        conn, addr = s.accept()
        threading.Thread(target=handle_client, args=(
            conn, addr), daemon=True).start()


if __name__ == "__main__":
    main()


# sudo apt install python3

# python3 manager.py

# cd distributed_logs
# python3 server.py --id 1 --skew -5 --peers 2,3

# cd distributed_logs
# python3 server.py --id 2 --skew 3 --peers 1,3


# cd distributed_logs
# python3 server.py --id 3 --skew 10 --peers 1,2


# python3 manager.py
# python3 server.py --id 1 --skew -5 --peers 2,3
# python3 server.py --id 2 --skew 3 --peers 1,3
# python3 server.py --id 3 --skew 10 --peers 1,2
