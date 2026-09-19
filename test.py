import socket
s = socket.socket()
s.bind(("127.0.0.1",5000))
s.close()