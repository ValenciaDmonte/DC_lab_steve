import socket

client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
client.connect(("127.0.0.1", 9000))

print("Connected to server.")
print("Commands: UPPER, LOWER, REVERSE, COUNT, TITLE\n")

while True:
    msg = input("You: ")
    client.send(msg.encode())

    data = client.recv(1024).decode()
    print("Server:", data)
