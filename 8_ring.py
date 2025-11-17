# ============================================================
#   RING ELECTION ALGORITHM — COMBINED FAILURE & NEW JOIN
# ============================================================

class Process:
    def __init__(self, pid):
        self.pid = pid
        self.alive = True
        self.leader = False

    def __repr__(self):
        r = "LEADER" if self.leader else "PROCESS"
        s = "UP" if self.alive else "DOWN"
        return f"[{r} id={self.pid} {s}]"


class RingElection:
    def __init__(self, n):
        self.processes = [Process(i + 1) for i in range(n)]
        self.n = n
        self.initialize_leader()

    def initialize_leader(self):
        leader = max(self.processes, key=lambda p: p.pid)
        leader.leader = True
        print(f"\n[INIT] Leader is Process {leader.pid}")

    def print_ring(self):
        print("\n=== CURRENT RING ===")
        for p in self.processes:
            print(" ", p)
        print("====================\n")

    def find(self, pid):
        return next(p for p in self.processes if p.pid == pid)

    def index_of(self, pid):
        for i, p in enumerate(self.processes):
            if p.pid == pid:
                return i
        return -1

    # -------------------------------------------
    # Simulate crash
    # -------------------------------------------
    def crash(self, pid):
        p = self.find(pid)
        p.alive = False
        p.leader = False
        print(f"\n*** CRASH: Process {pid} is now DOWN ***")

    # -------------------------------------------
    # Election Algorithm (prints list at each hop)
    # -------------------------------------------
    def start_election(self, initiator_id):
        print(f"\nELECTION STARTED by Process {initiator_id}")

        election_list = []
        start_index = self.index_of(initiator_id)
        election_list.append(initiator_id)

        print(f"  Election List: {election_list}")
        print("\n--- Passing Message Clockwise ---")

        next_index = (start_index + 1) % self.n

        while next_index != start_index:
            p = self.processes[next_index]

            if p.alive:
                print(f"  At Process {p.pid}: Alive → Adding ID")
                election_list.append(p.pid)
            else:
                print(f"  At Process {p.pid}: DOWN → Skipped")

            print(f"  Election List: {election_list}")

            next_index = (next_index + 1) % self.n

        # Determine leader
        new_leader = max(election_list)
        print(f"\nElection Finished — New Leader = {new_leader}")

        self.announce_leader(new_leader)

    # -------------------------------------------
    # Announce leader across ring
    # -------------------------------------------
    def announce_leader(self, leader_id):
        print("\n--- COORDINATOR MESSAGE ROUND ---")

        for p in self.processes:
            p.leader = False

        leader = self.find(leader_id)
        leader.leader = True

        for p in self.processes:
            if p.alive:
                print(
                    f"  Coordinator at Process {p.pid}: Leader = {leader_id}")

        print(f"\nFINAL LEADER = Process {leader_id}")

    # -------------------------------------------
    # NEW PROCESS JOINS → Automatically starts election
    # -------------------------------------------
    def join(self, new_pid):
        print(f"\n+++ NEW PROCESS JOINED: {new_pid} +++")

        new_p = Process(new_pid)
        self.processes.append(new_p)
        self.processes.sort(key=lambda p: p.pid)
        self.n = len(self.processes)

        self.print_ring()

        print(f"Process {new_pid} auto-starts election after joining!")
        self.start_election(new_pid)

    # -------------------------------------------
    # Combined Simulation
    # -------------------------------------------
    def simulate(self):
        self.print_ring()

        # Step 1: Leader crashes
        leader = max(self.processes, key=lambda p: p.pid)
        self.crash(leader.pid)
        self.print_ring()

        # Step 2: Smallest alive process starts election
        initiator = min([p.pid for p in self.processes if p.alive])
        self.start_election(initiator)
        self.print_ring()

        # Step 3: New high-ID process joins
        self.join(10)   # example new process
        self.print_ring()


# ============================================================
# MAIN DRIVER
# ============================================================
if __name__ == "__main__":
    sim = RingElection(n=5)
    sim.simulate()
