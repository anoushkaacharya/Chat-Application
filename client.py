import socket
import threading
client_socket=socket.socket(socket.AF_INET,socket.SOCK_STREAM)
client_socket.connect(("localhost",5001))
print("connected to server!")
# message="hello server"
username=input("enter you name: ")
client_socket.sendall((username+"\n").encode())

def receive_message_client():
    buffer = b""

    while True:
        try:
            data = client_socket.recv(1024)

            if not data:
                break

            buffer += data

            while b"\n" in buffer:
                line, buffer = buffer.split(b"\n", 1)
                message = line.decode(errors="replace")
                print("Message from server:", message)

        except OSError:
            break

    print("Disconnected from server.")

client_thread=threading.Thread(target=receive_message_client)
client_thread.start()
while True:
    try:
        message = input("You: ")

        if message == "/quit":
            client_socket.sendall("/quit\n".encode())
            break

        client_socket.sendall((message + "\n").encode())

    except OSError:
        print("Connection closed.")
        break
