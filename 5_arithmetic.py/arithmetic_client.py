import xmlrpc.client

proxy = xmlrpc.client.ServerProxy("http://localhost:8000/")

print("=======================================")
print("   Distributed Arithmetic RPC Client   ")
print("=======================================\n")

print("Available remote operations:")
help_data = proxy.help()
for k, v in help_data.items():
    print(f"  {k:15} → {v}")

print("\nType 'exit' to quit.\n")

while True:
    operation = input("Enter operation (add/sub/mul/div/power/help): ").strip()

    if operation == "exit":
        break

    if operation == "help":
        print("Available Functions:")
        print(proxy.help())
        continue

    if operation not in ["add", "sub", "mul", "div", "power"]:
        print("Invalid operation! Try again.")
        continue

    a = float(input("Enter first number: "))
    b = float(input("Enter second number: "))

    # Remote method invocation
    func = getattr(proxy, operation)
    result = func(a, b)

    print(f"Result from server: {result}\n")
