# ============================================================
#   Bully Algorithm Simulation (EXACT, CORRECT IMPLEMENTATION)
# ============================================================

from dataclasses import dataclass
from typing import List


@dataclass
class Node:
    node_id: int
    priority: int
    alive: bool = True
    coordinator: bool = False

    def __repr__(self):
        role = "COORD" if self.coordinator else "NODE"
        state = "UP" if self.alive else "DOWN"
        return f"[{role} id={self.node_id} pr={self.priority} {state}]"


class Bully:
    def __init__(self, nodes: List[Node]):
        # Sort nodes by priority (low → high)
        self.nodes = sorted(nodes, key=lambda n: n.priority)

    def find(self, node_id):
        return next((n for n in self.nodes if n.node_id == node_id), None)

    def highest_alive(self):
        alive = [n for n in self.nodes if n.alive]
        return max(alive, key=lambda n: n.priority)

    def announce(self, leader: Node):
        print(
            f"\nCOORDINATOR ANNOUNCEMENT: Node {leader.node_id} is the new COORDINATOR\n")
        for n in self.nodes:
            n.coordinator = False
        leader.coordinator = True

        for n in self.nodes:
            if n.node_id != leader.node_id and n.alive:
                print(f"  Node {leader.node_id} → informs Node {n.node_id}")

    # ======================================================
    # PERFECT BULLY ALGO — NO RECURSIVE ERROR
    # ======================================================
    def start_election(self, caller_id):
        caller = self.find(caller_id)

        if not caller or not caller.alive:
            print(f"Node {caller_id} cannot start election (DOWN)")
            return

        print(f"\nELECTION STARTED by Node {caller.node_id}")

        # Send ELECTION to all higher-priority alive nodes
        higher_nodes = [n for n in self.nodes if n.priority > caller.priority]
        received_ok = False

        for h in higher_nodes:
            if h.alive:
                print(f"  Node {caller.node_id} → ELECTION → Node {h.node_id}")
                print(f"    Node {h.node_id} responds: OK")
                received_ok = True
            else:
                print(
                    f"  Node {caller.node_id} → Node {h.node_id} is DOWN (no response)")

        # If NO higher node is alive → caller becomes coordinator
        if not received_ok:
            print(
                f"\nNo higher node responded → Node {caller.node_id} becomes COORDINATOR")
            self.announce(caller)
            return

        # ELSE: Wait for highest alive higher node to take over
        highest_alive = self.highest_alive()
        print(
            f"\nNode {caller.node_id} waits… Node {highest_alive.node_id} will take over election.")
        print(f"Node {highest_alive.node_id} becomes COORDINATOR")
        self.announce(highest_alive)

    # ===========================================================

    def crash(self, node_id):
        n = self.find(node_id)
        if n:
            n.alive = False
            print(f"\n*** CRASH: Node {node_id} is DOWN ***")

    def recover(self, node_id):
        n = self.find(node_id)
        if n:
            n.alive = True
            print(f"\n*** RECOVER: Node {node_id} is UP ***")
            # Per Bully, recovered node starts election if highest
            self.start_election(node_id)

    def print_state(self):
        print("\n=== SYSTEM STATE ===")
        for n in sorted(self.nodes, key=lambda x: x.priority, reverse=True):
            print("  ", n)
        print("====================")


# =====================================================
#   MAIN — FOLLOWS EXACT Q7 STEPS
# =====================================================
if __name__ == "__main__":

    nodes = [
        Node(1, 1),
        Node(2, 2),
        Node(3, 3),
        Node(4, 4),
        Node(5, 5),  # highest priority
    ]

    sim = Bully(nodes)

    sim.print_state()

    print("\nStep 1: Initial Coordinator Selection")
    leader = sim.highest_alive()
    sim.announce(leader)

    print("\nStep 2: Simulate Coordinator Failure")
    sim.crash(leader.node_id)
    sim.print_state()

    print("\nStep 3: Node 1 detects failure → starts election")
    sim.start_election(1)
    sim.print_state()

    print("\nStep 4: Recover Node 5 (highest priority)")
    sim.recover(5)
    sim.print_state()
