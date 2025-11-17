from xmlrpc.server import SimpleXMLRPCServer
from socketserver import ThreadingMixIn
import datetime

# ---- Multithreading mixin ----


class ThreadedRPCServer(ThreadingMixIn, SimpleXMLRPCServer):
    pass

# ---- Arithmetic functions ----


def add(a, b):
    print_log("add", a, b)
    return a + b


def sub(a, b):
    print_log("sub", a, b)
    return a - b


def mul(a, b):
    print_log("mul", a, b)
    return a * b


def div(a, b):
    print_log("div", a, b)
    if b == 0:
        return "Error: Division by zero"
    return a / b


def power(a, b):
    print_log("power", a, b)
    return a ** b


def print_log(op, a, b):
    print(f"[{datetime.datetime.now()}] {op}({a}, {b})")


def help():
    return {
        "add(a,b)": "Adds two numbers",
        "sub(a,b)": "Subtracts b from a",
        "mul(a,b)": "Multiplies two numbers",
        "div(a,b)": "Divides a by b",
        "power(a,b)": "Computes a^b",
        "help()": "Shows available functions"
    }


# ---- Create multithreaded RPC server ----
server = ThreadedRPCServer(("0.0.0.0", 8000))
print("===== MULTITHREADED ARITHMETIC RPC SERVER RUNNING =====")

server.register_function(add, "add")
server.register_function(sub, "sub")
server.register_function(mul, "mul")
server.register_function(div, "div")
server.register_function(power, "power")
server.register_function(help, "help")

server.serve_forever()
