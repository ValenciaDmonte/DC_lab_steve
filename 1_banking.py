"""
Q1: Distributed Banking System Simulation
-----------------------------------------

A distributed banking application runs across multiple servers,
each responsible for handling a set of customers.

If the primary server crashes, a new leader server must be elected
using an Election Algorithm (here: Bully Algorithm).

The leader is responsible for:
- synchronizing account balances (replication to other servers)
- ensuring clock synchronization between servers to maintain transaction ordering.

This simulation shows:
- Leader election after a crash
- Simple monitoring for leader failure
- Clock synchronization using Lamport Logical Clocks
- Clients performing transactions consistently before and after leader election

Clock Synchronization (which and why?):
---------------------------------------
We use LAMPORT LOGICAL CLOCKS because:
- We only care about the ORDER of transactions, not real-world timestamps.
- Physical clock sync (NTP, etc.) is complex and still approximate.
- Lamport clocks are simple and guarantee a consistent global order of events
  when combined with a tie-breaker (e.g., leader/server ID).
- Commonly used in distributed systems for ordering (e.g., distributed logs, databases).

Communication:
--------------
In a real system, servers would use REST APIs / RPC / WebSockets.
Here, for simplicity, inter-server communication is simulated using
DIRECT METHOD CALLS (can be explained as a form of RPC in viva).
"""

from dataclasses import dataclass, field
from typing import Dict, List, Tuple, Optional


# ============================================================
#  LAMPORT LOGICAL CLOCK
# ============================================================

class LamportClock:
    def __init__(self):
        self.time = 0

    def tick(self) -> int:
        """Local event (e.g., sending a message / processing a request)"""
        self.time += 1
        return self.time

    def update(self, received_time: int) -> int:
        """On receiving a message with timestamp 'received_time'"""
        self.time = max(self.time, received_time) + 1
        return self.time

    def __repr__(self):
        return f"L({self.time})"


# ============================================================
#  TRANSACTION DATA
# ============================================================

@dataclass
class Transaction:
    account_id: str
    amount: int         # +ve = deposit, -ve = withdraw
    client_name: str
    origin_server_id: int
    timestamp: Tuple[int, int] = field(default_factory=lambda: (0, 0))
    # timestamp = (Lamport time, leader_id)


# ============================================================
#  SERVER CLASS
# ============================================================

@dataclass
class Server:
    server_id: int
    priority: int
    accounts: Dict[str, int]
    is_leader: bool = False
    is_alive: bool = True
    clock: LamportClock = field(default_factory=LamportClock)
    global_log: List[Transaction] = field(default_factory=list)

    def __repr__(self):
        role = "LEADER" if self.is_leader else "FOLLOWER"
        status = "UP" if self.is_alive else "DOWN"
        return (f"Server(id={self.server_id}, pr={self.priority}, "
                f"{role}, {status}, clock={self.clock})")

    # ---------------- Banking Operations -------------------

    def _apply_to_state(self, tx: Transaction, validate: bool) -> bool:
        """
        Apply transaction to local account state.

        validate = True  -> leader: check insufficient funds
        validate = False -> follower: trust leader, no validation
        """
        if tx.account_id not in self.accounts:
            # Create account on first use (simple assumption)
            self.accounts[tx.account_id] = 0

        new_balance = self.accounts[tx.account_id] + tx.amount

        # Only leader validates funds
        if validate and new_balance < 0:
            print(f"   [Server {self.server_id}] DECLINED TX for {tx.account_id} "
                  f"(insufficient funds)")
            # Log the declined attempt on leader for audit
            self.global_log.append(tx)
            return False

        # Apply balance change
        self.accounts[tx.account_id] = new_balance
        print(f"   [Server {self.server_id}] Applied TX: "
              f"{tx.account_id} -> {self.accounts[tx.account_id]}")

        self.global_log.append(tx)
        return True

    def apply_transaction_as_leader(self, tx: Transaction, all_servers: List["Server"]):
        """
        Called only on the leader.
        - Assign Lamport timestamp
        - Validate + apply locally
        - If valid, broadcast to followers
        """
        if not self.is_leader or not self.is_alive:
            raise RuntimeError(
                f"Server {self.server_id} is not an active leader.")

        # Leader local event
        logical_time = self.clock.tick()
        tx.timestamp = (logical_time, self.server_id)

        print(f"\n[Leader {self.server_id}] Processing TX: "
              f"{tx.account_id} {tx.amount} by {tx.client_name} "
              f"@ Lamport={tx.timestamp}")

        # Apply on leader with validation
        ok = self._apply_to_state(tx, validate=True)
        if not ok:
            print(
                f"   [Leader {self.server_id}] TX declined. Not broadcasting.")
            return

        # Simulate broadcasting to all other servers
        for s in all_servers:
            if s.server_id != self.server_id and s.is_alive:
                s.receive_transaction(tx)

    def receive_transaction(self, tx: Transaction):
        """
        Called on followers when leader broadcasts a transaction.
        Followers do NOT revalidate, they just apply it.
        """
        if not self.is_alive:
            return

        # Update Lamport clock on receive
        self.clock.update(tx.timestamp[0])
        self._apply_to_state(tx, validate=False)

    def handle_client_request(self, tx: Transaction, all_servers: List["Server"], leader: Optional["Server"]):
        """
        Client connects to THIS server to make a transaction.
        This server forwards the request to the leader (simulated RPC).
        """
        if not self.is_alive:
            print(
                f"[Client -> Server {self.server_id}] FAILED (server is DOWN)")
            return

        print(f"\n[Client -> Server {self.server_id}] Request: "
              f"{tx.account_id} {tx.amount} by {tx.client_name}")

        # Local event for sending to leader
        self.clock.tick()

        if leader is None or not leader.is_alive:
            print("   Leader unavailable. Transaction cannot be processed right now.")
            return

        # Leader receives the request: update leader's clock from sender
        leader.clock.update(self.clock.time)

        # Leader processes transaction and broadcasts
        leader.apply_transaction_as_leader(tx, all_servers)

    # -------------- Monitoring Algorithm -------------------

    def check_leader(self, leader: Optional["Server"]) -> bool:
        """
        Simple monitoring:
        - Just checks the leader's is_alive flag (like a ping).
        - If leader is down, returns False so election can start.
        """
        if leader is None or not leader.is_alive:
            print(f"[Server {self.server_id}] Leader seems DOWN.")
            return False
        return True


# ============================================================
#  BULLY ELECTION ALGORITHM
# ============================================================

def bully_election(servers: List[Server], caller_id: int) -> Optional[Server]:
    """
    Simple Bully Algorithm:
    - Caller suspects leader is down and starts election.
    - Caller checks for higher-priority servers that are alive.
    - If none, caller becomes leader.
    - Otherwise, the highest-priority alive server becomes leader.
    """
    caller = next(s for s in servers if s.server_id == caller_id)

    if not caller.is_alive:
        print(
            f"[Election] Caller {caller_id} is not alive. Cannot start election.")
        return None

    print(f"\n[ELECTION] Server {caller_id} starting Bully Election...")

    higher_alive = [s for s in servers if s.priority >
                    caller.priority and s.is_alive]

    if not higher_alive:
        # Caller becomes leader
        for s in servers:
            s.is_leader = False
        caller.is_leader = True
        print(f"[ELECTION] No higher-priority servers alive. "
              f"Server {caller_id} becomes LEADER.")
        return caller

    print(
        f"[ELECTION] Higher-priority alive servers: {[s.server_id for s in higher_alive]}")

    # For simplicity, we directly choose the max priority server as new leader.
    new_leader = max(higher_alive, key=lambda s: s.priority)

    for s in servers:
        s.is_leader = False
    new_leader.is_leader = True

    # Sync new leader's clock to maximum of all alive servers (logical clock sync)
    max_clock = max(s.clock.time for s in servers if s.is_alive)
    new_leader.clock.time = max(new_leader.clock.time, max_clock)

    print(f"[ELECTION] New Leader = Server {new_leader.server_id} "
          f"(priority={new_leader.priority}), clock synced to {new_leader.clock.time}")
    return new_leader


# ============================================================
#  UTILITY: PRINT SYSTEM STATE
# ============================================================

def print_system_state(servers: List[Server]):
    print("\n================ SYSTEM STATE ================")
    for s in servers:
        print(s)
        print(f"   Accounts: {s.accounts}")
        print(
            f"   Log: {[(t.account_id, t.amount, t.timestamp) for t in s.global_log]}")
    print("==============================================\n")


# ============================================================
#  INITIAL ACCOUNT SYNCHRONIZATION (LEADER REPLICATION)
# ============================================================

def synchronize_accounts(servers: List[Server], leader: Server):
    """
    Leader collects all accounts from all servers,
    builds a merged global view, and pushes it to everyone.
    This simulates "leader is responsible for synchronizing account balances".
    """
    print("\n[SYNC] Leader synchronizing initial account balances across servers...")
    merged: Dict[str, int] = {}
    for s in servers:
        for acc, bal in s.accounts.items():
            if acc not in merged:
                merged[acc] = bal
    for s in servers:
        s.accounts = dict(merged)
    print("[SYNC] All servers now share replicated account state:", merged)


# ============================================================
#  MAIN SIMULATION (DEMO FOR LAB)
# ============================================================

def main():
    # Step 1: Create servers with different initial accounts
    servers = [
        Server(server_id=1, priority=1, accounts={"A": 100, "B": 200}),
        Server(server_id=2, priority=2, accounts={"C": 300}),
        Server(server_id=3, priority=3, accounts={
               "D": 400}),  # highest priority
    ]

    # Step 2: Initial leader (highest-priority alive server)
    initial_leader = max(servers, key=lambda s: s.priority)
    initial_leader.is_leader = True
    leader = initial_leader

    print("\n[INIT] Initial leader is Server", leader.server_id)
    print_system_state(servers)

    # Step 2.5: Leader synchronizes initial accounts (replication)
    synchronize_accounts(servers, leader)
    print_system_state(servers)

    # ----------------- BEFORE LEADER CRASH -----------------

    # Client1 deposits +50 into A via Server 1
    tx1 = Transaction(account_id="A", amount=+50,
                      client_name="Client1", origin_server_id=1)
    servers[0].handle_client_request(tx1, servers, leader)

    # Client2 withdraws -100 from B via Server 2
    tx2 = Transaction(account_id="B", amount=-100,
                      client_name="Client2", origin_server_id=2)
    servers[1].handle_client_request(tx2, servers, leader)

    print_system_state(servers)

    # ----------------- LEADER CRASH -----------------

    print(f"\n[CRASH] Leader Server {leader.server_id} has CRASHED!")
    leader.is_alive = False

    # Monitoring: some follower checks leader and finds it down
    detector = servers[0]  # Let's say Server 1 detects failure
    if not detector.check_leader(leader):
        leader = bully_election(servers, caller_id=detector.server_id)

    print_system_state(servers)

    # ----------------- AFTER LEADER CRASH (NEW LEADER) -----------------

    # Client3 deposits +200 into C via Server 3
    tx3 = Transaction(account_id="C", amount=+200,
                      client_name="Client3", origin_server_id=3)
    servers[2].handle_client_request(tx3, servers, leader)

    # Client4 withdraws -50 from A via Server 2
    tx4 = Transaction(account_id="A", amount=-50,
                      client_name="Client4", origin_server_id=2)
    servers[1].handle_client_request(tx4, servers, leader)

    print_system_state(servers)

    # ----------------- GLOBAL ORDERED LOG (FROM LEADER VIEW) -----------------

    print("========= GLOBAL TRANSACTION LOG (from current leader) =========")
    # Sort by (LamportTime, LeaderID) to show total order
    ordered_log = sorted(leader.global_log, key=lambda t: t.timestamp)
    for t in ordered_log:
        print(f"TS={t.timestamp}, Account={t.account_id}, "
              f"Amount={t.amount}, Client={t.client_name}, "
              f"OriginServer={t.origin_server_id}")
    print("=================================================================")


if __name__ == "__main__":
    main()
