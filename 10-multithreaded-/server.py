import socket
import threading


def process_message(message):
    """
    Supported commands:
    UPPER text
    LOWER text
    REVERSE text
    COUNT text
    TITLE text
    """

    try:
        parts = message.split(" ", 1)

        if len(parts) < 2:
            return "ERROR: Please provide a valid command and text"

        cmd = parts[0].upper()
        text = parts[1]

        if cmd == "UPPER":
            return text.upper()

        elif cmd == "LOWER":
            return text.lower()

        elif cmd == "REVERSE":
            return text[::-1]

        elif cmd == "COUNT":
            return f"Word Count: {len(text.split())}"

        elif cmd == "TITLE":
            return text.title()

        else:
            return "ERROR: Unknown command"

    except:
        return "ERROR: Invalid input"


def handle_client(client_socket, address):
    print(f"[+] Connected to {address}")

    while True:
        data = client_socket.recv(1024).decode()

        if not data:
            print(f"[-] Client {address} disconnected")
            break

        print(f"[Client {address}] {data}")

        response = process_message(data)
        client_socket.send(response.encode())

    client_socket.close()


def start_server():
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.bind(("0.0.0.0", 9000))
    server_socket.listen(5)

    print("[*] Server running on port 9000")
    print("[*] Available Commands: UPPER, LOWER, REVERSE, COUNT, TITLE\n")

    while True:
        client_socket, address = server_socket.accept()
        thread = threading.Thread(
            target=handle_client, args=(client_socket, address))
        thread.daemon = True
        thread.start()
        print(f"[ACTIVE CLIENTS] {threading.active_count() - 1}")


if __name__ == "__main__":
    start_server()


# sudo apt update
# sudo apt upgrade -y

# sudo apt install python3 python3-pip -y


# termianl 1:

# python3 server.py


# terminal 2:
# python3 client.py

# UPPER hello world
# LOWER HI THERE
# REVERSE apple
# COUNT this is a test message
# TITLE welcome to networking
