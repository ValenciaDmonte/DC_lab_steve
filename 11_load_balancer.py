import threading
import time
import random


class BackendServer:
    def __init__(self, server_id):
        self.server_id = server_id
        self.active_connections = 0
        self.total_handled = 0
        self.lock = threading.Lock()

    def handle_request(self, request_id):
        with self.lock:
            self.active_connections += 1
            self.total_handled += 1

        print(
            f"[Server {self.server_id}] START Request {request_id} | Active={self.active_connections}")

        # simulate processing time
        time.sleep(random.uniform(0.5, 1.2))

        with self.lock:
            self.active_connections -= 1

        print(
            f"[Server {self.server_id}] END Request {request_id} | Active={self.active_connections}")


class LoadBalancer:
    def __init__(self, servers):
        self.servers = servers
        self.current_index = 0  # for round robin

    def get_server_round_robin(self):
        server = self.servers[self.current_index]
        self.current_index = (self.current_index + 1) % len(self.servers)
        return server

    def get_server_least_connections(self):
        # choose server with least active connections (tie broken by server_id order)
        return min(self.servers, key=lambda s: (s.active_connections, s.server_id))

    def send_request(self, request_id, mode):
        if mode == 1:
            server = self.get_server_round_robin()
        elif mode == 2:
            server = self.get_server_least_connections()
        else:
            return None

        thread = threading.Thread(
            target=server.handle_request, args=(request_id,))
        thread.start()
        return thread


def create_servers(n):
    return [BackendServer(i) for i in range(1, n + 1)]


def run_simulation(num_servers, num_requests, mode):
    # create fresh servers for each simulation run (avoids accumulating totals)
    servers = create_servers(num_servers)
    lb = LoadBalancer(servers)

    threads = []
    for req in range(1, num_requests + 1):
        t = lb.send_request(req, mode)
        if t:
            threads.append(t)
        # simulate arrival rate
        time.sleep(0.3)

    # wait for all threads to finish
    for t in threads:
        t.join()

    # print summary for this run only
    print("\n=== LOAD DISTRIBUTION SUMMARY ===")
    total = 0
    for s in servers:
        print(f"Server {s.server_id}: handled {s.total_handled} requests")
        total += s.total_handled
    print("Total handled (should equal requests):", total)
    print("=================================")


def main():
    NUM_SERVERS = 3  # you can change this
    while True:
        print("\n===== LOAD BALANCER MENU =====")
        print("1. Round Robin")
        print("2. Least Connections")
        print("3. Exit")
        try:
            choice = int(input("Enter your choice: ").strip())
        except ValueError:
            print("Please enter a number (1-3).")
            continue

        if choice == 3:
            print("Exiting program...")
            break
        if choice not in (1, 2):
            print("Invalid choice, try again.")
            continue

        mode_name = "ROUND ROBIN" if choice == 1 else "LEAST CONNECTIONS"
        print(f"\n=== {mode_name} LOAD BALANCING ===")

        try:
            num_requests = int(
                input("Enter number of requests to simulate: ").strip())
            if num_requests <= 0:
                print("Number of requests must be positive.")
                continue
        except ValueError:
            print("Please enter a valid integer for number of requests.")
            continue

        # Run a fresh simulation (fresh servers)
        run_simulation(NUM_SERVERS, num_requests, choice)


if __name__ == "__main__":
    main()
