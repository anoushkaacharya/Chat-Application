import socket
import threading
server_socket=socket.socket(socket.AF_INET,socket.SOCK_STREAM)
server_socket.bind(("localhost",5001))
server_socket.listen()
clients=[]                                      #this will store all the connected clients
user_names={}   
clients_lock=threading.Lock()                       
print("server is waiting for clients...")

#broadcasting msg with thread lock
def broadcast(message):
    with clients_lock:
        connected_clients=list(clients)
    for client in connected_clients:
        try:
            client.sendall((message+"\n").encode())
        except OSError:
             print("A client could not receive the message")
def receive_line(client_socket):
    data = b""

    while True:
        chunk = client_socket.recv(1)

        if not chunk:
            return None

        if chunk == b"\n":
            return data.decode()

        data += chunk

def handle_clients(client_socket, client_address):
    print("connected", client_address)
    username=None
    joined=False
    try:
        username = receive_line(client_socket)

        if username is None:
            return
        if not username.strip() or " " in username or username.startswith("/"):
                    client_socket.sendall(
                        "Invalid username. No spaces, and it cannot start with '/'.\n".encode()
                    )
                    return
        
        with clients_lock:
            if username in user_names.values():
                client_socket.sendall(
                    "Username already taken. Choose another username.\n".encode()
                )
                return
            user_names[client_socket] = username
        joined =True
        print(username, "joined the chat")

        join_message = "*** " + username + " joined the chat ***"

        broadcast(join_message)
    
        buffer = b""

        while True:
            data = client_socket.recv(1024)

            if not data:
                break

            buffer += data

            while b"\n" in buffer:
                line, buffer = buffer.split(b"\n", 1)
                message = line.decode(errors="replace")
                if message == "/quit":
                    return

                if message=="/msg" or message.startswith("/msg "):
                    parts=message.split(" ",2)
                    
                    if len(parts)<3 or not parts[2].strip():
                        client_socket.sendall("usage:/msg username message\n".encode())
                        continue

                    target_username=parts[1]
                    message_text=parts[2]
                    target_socket=None
                    with clients_lock:
                        for registered_socket, registered_username in user_names.items():
                            if registered_username == target_username:
                                target_socket = registered_socket
                                break
                    if target_socket is None:
                        client_socket.sendall(("User"+target_username+"is not online\n").encode())
                        continue
                    else:
                        private_message = (
                            "[Private] " + username + ": " + message_text
                        )
                        try:
                            target_socket.sendall((private_message+"\n").encode())
                        except OSError:
                            client_socket.sendall(
                                "Could not deliver the message\n".encode()
                            )
                    continue

                if message=="/users":
                    with clients_lock:
                        online_users=list(user_names.values())

                    response = "Online users:" + ",".join(online_users)

                    client_socket.sendall((response+"\n").encode())
                    continue
                if message == "/help":
                    help_message = (
                            "Available commands: "
                            "/help - Show available commands | "
                            "/users - Show online users | "
                            "/msg username message - Send private message | "
                            "/quit - Leave the chat"
                        )

                    client_socket.sendall((help_message + "\n").encode())
                    continue

            
                print(username," : ",message)
                full_message=username+" : "+message

                broadcast(full_message)

    except ConnectionResetError as e:
        print(username,"disconnected unexpectedly",e)

    finally:
        with clients_lock:
            if client_socket in clients:
                clients.remove(client_socket)
            user_names.pop(client_socket, None)
        if joined:
            leave_message="***"+ username+" left the chat ***"

            broadcast(leave_message)
        client_socket.close()

              
server_socket.settimeout(1.0)   # wake up every second so Ctrl+C is noticed

try:
    while True:
        try:
            client_socket, client_address = server_socket.accept()
        except socket.timeout:
            continue
        client_socket.settimeout(None)   # client sockets stay fully blocking
        with clients_lock:
            clients.append(client_socket)
        client_thread = threading.Thread(
        target=handle_clients,
        args=(client_socket, client_address),
        daemon=True
        )
        client_thread.start()
except KeyboardInterrupt:
    print("\nServer is shutting down...")
    broadcast("Server is shutting down. Please disconnect.")

finally:
    server_socket.close()