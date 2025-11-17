#!/usr/bin/env python3
# client.py

from xmlrpc.client import ServerProxy
import json
import textwrap
import time

proxy = ServerProxy("http://localhost:8000/", allow_none=True)

# =====================================
# Code Snippet Sent to Server for Execution
# =====================================
CODE = textwrap.dedent("""
print("=== Remote Code Execution Started ===")

# Sorting example
nums = [9, 3, 1, 7, 5]
nums.sort()
print("Sorted list:", nums)

# Mathematical computation
total = 0
for i in range(1, 50000):
    total += i
print("Sum 1..49999 =", total)

# String processing
text = "Distributed Systems"
print("Uppercase:", text.upper())

# NEW EXAMPLE → Matrix Multiplication (2x2)
A = [[1, 2],
     [3, 4]]
B = [[5, 6],
     [7, 8]]

C = [[0, 0],
     [0, 0]]

for i in range(2):
    for j in range(2):
        for k in range(2):
            C[i][j] += A[i][k] * B[k][j]

print("Matrix Multiplication Result:", C)

print("=== Execution Done ===")
""")

print("Sending code to server...\n")
time.sleep(0.5)

response = proxy.execute(CODE)

print("========== SERVER RESPONSE ==========")
print(json.dumps(response, indent=4))
print("=====================================")
