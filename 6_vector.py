# ============================================
#  VECTOR CLOCK SIMULATION (4 PROCESSES)
# ============================================

class Process:
    def __init__(self, pid, total_processes):
        self.pid = pid
        self.total = total_processes
        self.clock = [0] * total_processes
        self.event_log = []

    def internal_event(self, name):
        self.clock[self.pid] += 1
        self.event_log.append((name, list(self.clock)))
        print(f"P{self.pid+1} INTERNAL {name}: {self.clock}")

    def send_event(self, name, receiver):
        self.clock[self.pid] += 1
        timestamp = list(self.clock)
        self.event_log.append((name, timestamp))
        print(f"P{self.pid+1} SEND {name} → P{receiver.pid+1}: {timestamp}")
        receiver.receive_event(name + "_recv", timestamp)

    def receive_event(self, name, msg_timestamp):
        print(f"P{self.pid+1} RECEIVED message {name} with {msg_timestamp}")

        # elementwise max
        for i in range(self.total):
            self.clock[i] = max(self.clock[i], msg_timestamp[i])

        # increment own entry
        self.clock[self.pid] += 1

        self.event_log.append((name, list(self.clock)))
        print(f"P{self.pid+1} AFTER RECEIVE {name}: {self.clock}")


# ================================
# MAIN SCENARIO
# ================================

def simulate():
    print("\n====== VECTOR CLOCK SIMULATION (4 PROCESSES) ======\n")

    # Create processes
    P1 = Process(0, 4)
    P2 = Process(1, 4)
    P3 = Process(2, 4)
    P4 = Process(3, 4)

    # -------------------------
    # EVENTS (custom scenario)
    # -------------------------

    # P1 internal
    P1.internal_event("e1")

    # P2 internal
    P2.internal_event("e2")

    # P3 internal twice
    P3.internal_event("e3")
    P3.internal_event("e4")

    # P1 → P2
    P1.send_event("m1", P2)

    # P2 internal
    P2.internal_event("e5")

    # P2 → P3
    P2.send_event("m2", P3)

    # P4 internal
    P4.internal_event("e6")

    # P3 internal
    P3.internal_event("e7")

    # P3 → P4
    P3.send_event("m3", P4)

    # P4 internal twice
    P4.internal_event("e8")
    P4.internal_event("e9")

    # P4 → P1
    P4.send_event("m4", P1)

    # -------------------------
    # FINAL OUTPUT
    # -------------------------

    print("\n===== FINAL VECTOR CLOCKS =====")
    print("P1:", P1.clock)
    print("P2:", P2.clock)
    print("P3:", P3.clock)
    print("P4:", P4.clock)

    print("\n===== EVENT LOGS =====")
    print("P1:", P1.event_log)
    print("P2:", P2.event_log)
    print("P3:", P3.event_log)
    print("P4:", P4.event_log)

    print("\n====== END OF SIMULATION ======")


if __name__ == "__main__":
    simulate()
